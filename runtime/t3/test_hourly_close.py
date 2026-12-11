"""Scheduling recovery and real native-contract shapes, using isolated fixtures."""
from copy import deepcopy
from datetime import datetime, timezone
import unittest
from hourly_close import activity, boundary, dispatch, instant, pending_hours, PREFIX, refresh

NOW = datetime(2026, 10, 25, 15, 0, tzinfo=timezone.utc)
PROJECT = {"name": "Fixture", "projectId": "p1", "coordinatorThreadId": "c1", "guideAbsolute": "/fixture/guide.md"}
KEY = "2026-10-25T15:00:00+00:00"


def saved(run=None):
    return {"pendingHours": [KEY], "threads": {"c1": {"runs": {"r1": run or {
        "requestedAt": "2026-10-25T14:40:00Z", "completedAt": "2026-10-25T14:45:00Z"}},
        "activeRunId": "r1" if run and run.get("status") == "running" else None, "markers": {}}}}


class SchedulingTests(unittest.TestCase):
    def test_finished_worker_is_closed_without_interrupt(self):
        state, calls = saved(), []
        def send(tid, text):
            calls.append((tid, text))
            return {"threadId": tid, "runId": "finalizer"}
        self.assertIn("queued", dispatch(PROJECT, state, send, lambda: None))
        self.assertEqual(calls[0][0], "c1")
        self.assertIn("steering questions", calls[0][1])
        self.assertTrue(state["threads"]["c1"]["runs"]["finalizer"]["finalizer"])

    def test_completion_just_after_boundary_still_counts(self):
        state = saved({"requestedAt": "2026-10-25T14:59:00Z", "completedAt": "2026-10-25T15:00:01Z"})
        self.assertTrue(activity(state, instant("2026-10-25T14:00:00Z"), instant(KEY)))

    def test_new_run_on_old_thread_does_not_count_for_previous_hour(self):
        state = saved({"requestedAt": "2026-10-25T15:00:01Z", "completedAt": None, "status": "running"})
        self.assertFalse(activity(state, instant("2026-10-25T14:00:00Z"), instant(KEY)))

    def test_long_running_worker_counts(self):
        state = saved({"requestedAt": "2026-10-24T10:00:00Z", "completedAt": None, "status": "running"})
        self.assertTrue(activity(state, instant("2026-10-25T14:00:00Z"), instant(KEY)))

    def test_idle_and_old_finalizer_runs_do_not_wake_agent(self):
        state = saved({"requestedAt": "2026-10-25T14:00:00Z", "completedAt": None, "finalizer": True})
        calls = []
        self.assertEqual(dispatch(PROJECT, state, lambda *a: calls.append(a), lambda: None), "no verified activity")
        self.assertEqual(calls, [])

    def test_stale_running_metadata_outside_recent_page_does_not_wake_agent(self):
        state = saved({"requestedAt": "2026-10-24T10:00:00Z", "completedAt": None, "status": "running"})
        read, _ = HistoryTests().reader()
        refresh(PROJECT, state, read)
        # The cached status is stale; the native thread has no active run.
        self.assertEqual(state["threads"]["c1"]["runs"]["r1"]["status"], "running")
        self.assertFalse(activity(state, instant("2026-10-25T15:00:00Z"), instant("2026-10-25T16:00:00Z")))

    def test_failed_send_is_written_ahead_and_does_not_retry_ambiguously(self):
        state, persisted = saved(), []
        def fail(*_):
            self.assertIn("outbox", persisted[-1])
            raise OSError("synthetic lost response")
        with self.assertRaises(OSError):
            dispatch(PROJECT, state, fail, lambda: persisted.append(deepcopy(state)))
        self.assertEqual(state["pendingHours"], [KEY])
        notices = []
        def notice(tid, text):
            notices.append(text)
            return {"threadId":tid,"runId":"notice"}
        self.assertIn("uncertain", dispatch(PROJECT, state, notice, lambda: None))
        self.assertIn("retry/hold", notices[0])

    def test_missed_intervals_survive_a_later_boundary(self):
        state = {"lastBoundary": KEY, "pendingHours": [KEY]}
        pending_hours(state, datetime(2026, 10, 25, 17, tzinfo=timezone.utc), "America/New_York")
        self.assertEqual(len(state["pendingHours"]), 3)
        self.assertEqual(state["pendingHours"][0], KEY)

    def test_delivery_receipt_recovers_after_crash_without_resending(self):
        state = saved()
        state["outbox"] = {"marker": "marker", "hours": [KEY], "status": "delivery-uncertain"}
        state["threads"]["c1"]["markers"]["marker"] = "r2"
        def fail(*_):
            raise AssertionError("must not resend")
        self.assertEqual(dispatch(PROJECT, state, fail, lambda: None), "delivery-recovered")
        self.assertEqual(state["pendingHours"], [])

    def test_missing_old_metadata_does_not_invent_activity_across_idle_gap(self):
        state = saved({"requestedAt":"2026-10-24T12:00:00Z"})
        state["threads"]["c1"]["runs"]["r2"] = {"requestedAt":"2026-10-25T16:00:00Z"}
        self.assertFalse(activity(state, instant("2026-10-25T14:00:00Z"), instant(KEY)))

    def test_uncertain_old_close_does_not_block_new_hours(self):
        state = saved()
        old = "2026-10-25T14:00:00+00:00"
        state["pendingHours"] = [old, KEY]
        state["outbox"] = {"marker":"unknown", "hours":[old]}
        sends=[]
        def send(tid, text):
            sends.append(text)
            return {"threadId":tid,"runId":"sent-"+str(len(sends))}
        result=dispatch(PROJECT,state,send,lambda:None)
        self.assertIn("queued; completion unverified",result)
        self.assertEqual(state["pendingHours"],[old])
        self.assertTrue(any("retry/hold" in text for text in sends))
        self.assertTrue(any(text.startswith(PREFIX) for text in sends))

    def test_dry_run_never_sends_or_persists(self):
        state = saved()
        def fail(*_):
            raise AssertionError("unexpected mutation")
        self.assertEqual(dispatch(PROJECT, state, fail, fail, True), "would-queue")

    def test_same_boundary_does_not_duplicate_handled_hour(self):
        state = {"lastBoundary": KEY, "lastHandledHour": KEY, "pendingHours": []}
        pending_hours(state, NOW, "America/New_York")
        self.assertEqual(state["pendingHours"], [])

    def test_repeated_daylight_saving_hour_has_distinct_keys(self):
        a = boundary(datetime(2026, 11, 1, 5, tzinfo=timezone.utc), "America/New_York")
        b = boundary(datetime(2026, 11, 1, 6, tzinfo=timezone.utc), "America/New_York")
        self.assertNotEqual(a, b)
        self.assertEqual((instant(b)-instant(a)).total_seconds(), 3600)

    def test_unknown_queue_receipt_remains_uncertain(self):
        state = saved()
        with self.assertRaises(ValueError):
            dispatch(PROJECT, state, lambda *_: {}, lambda: None)
        self.assertIn("outbox", state)


class HistoryTests(unittest.TestCase):
    def reader(self, foreign=False, stuck=False):
        calls = []
        def read(name, arguments):
            calls.append((name, arguments))
            if name == "t3_thread_list":
                return {"threads": [{"threadId": "c1"}], "nextCursor": None}
            after = arguments.get("afterPosition")
            items = ([{"position": n, "type": "assistant_message", "runId": "r1",
                       "text": "", "updatedAt": "2026-10-25T14:05:00Z"} for n in range(100)]
                     if after is None else [{"position": 100, "type": "user_message", "runId": "r2",
                         "text": PREFIX+"receipt]", "updatedAt": "2026-10-25T14:10:00Z"}])
            return {"thread": {"projectId": "foreign" if foreign else "p1"},
                    "recentRuns": [{"runId": "r2", "requestedAt": "2026-10-25T14:10:00Z", "completedAt": None}],
                    "items": items, "nextPosition": 99 if after is None or stuck else 100,
                    "hasMore": after is None or stuck}
        return read, calls

    def test_marker_beyond_first_hundred_messages_is_retained(self):
        read, calls = self.reader()
        state = {}
        refresh(PROJECT, state, read)
        self.assertEqual(len(calls), 3)
        self.assertTrue(state["threads"]["c1"]["runs"]["r2"]["finalizer"])
        self.assertIn(PREFIX+"receipt]", state["threads"]["c1"]["markers"])
        self.assertTrue(calls[0][1]["includeSubagents"])

    def test_finalizer_classification_survives_later_run_metadata_refresh(self):
        read, _ = self.reader()
        state = {}
        refresh(PROJECT, state, read)
        refresh(PROJECT, state, read)
        self.assertTrue(state["threads"]["c1"]["runs"]["r2"]["finalizer"])

    def test_foreign_project_is_rejected(self):
        read, _ = self.reader(foreign=True)
        with self.assertRaises(ValueError):
            refresh(PROJECT, {}, read)

    def test_stuck_history_cursor_fails_visibly(self):
        read, _ = self.reader(stuck=True)
        with self.assertRaises(ValueError):
            refresh(PROJECT, {}, read)


if __name__ == "__main__":
    unittest.main()
