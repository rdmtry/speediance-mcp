import json
import unittest

from speediance_mcp.speediance.telemetry import strength_telemetry


class StrengthTelemetryTests(unittest.TestCase):
    def test_ragged_channels_are_independent_and_nulls_preserved(self):
        payload = [{"actionLibraryName": "Test row", "forceControlScore": 0,
                    "finishedReps": [{"finishedCount": 3, "leftRight": "1",
                        "trainingInfoDetail": {"leftWatts": "100,,80",
                                               "rightWatts": [90, 85],
                                               "leftWeights": [12, 12, 12],
                                               "weights": [99, 99],
                                               "leftAmplitudes": [0.5, 0.4, 0.3],
                                               "leftFinishedTimes": [1, 2],
                                               "leftMinRopeLengths": [1, 2, 3, 4]}}]}]
        result = strength_telemetry(payload, "kg")
        ex = result["exercises"][0]
        channels = ex["sets"][0]["channels"]
        self.assertTrue(result["available"])
        self.assertEqual(channels["leftWatts"]["values"], [100.0, None, 80.0])
        self.assertEqual(channels["rightWatts"]["sampleCount"], 2)
        self.assertEqual(channels["leftWeights"]["unit"], "kg")
        self.assertEqual(channels["leftAmplitudes"]["unit"], "m")
        self.assertIsNone(channels["leftFinishedTimes"]["unit"])
        self.assertNotIn("weights", channels)
        self.assertNotIn("leftMinRopeLengths", channels)
        self.assertEqual(ex["deviceScores"]["forceControlScore"], 0)
        self.assertEqual(ex["sets"][0]["side"], 1)

    def test_no_recorded_telemetry(self):
        result = strength_telemetry([{"finishedReps": [{"finishedCount": 0}]}], "kg")
        self.assertFalse(result["available"])
        self.assertEqual(result["exercises"][0]["sets"][0]["channels"], {})
        self.assertFalse(strength_telemetry(None, "kg")["available"])

    def test_bad_values_are_safe_json_and_keep_positions(self):
        payload = [{"finishedReps": [{"trainingInfoDetail": {
            "leftWatts": [True, float("nan"), "bad", float("inf"), 0],
            "rightWatts": {"unexpected": 1}, "leftWeights": ""}}]}]
        result = strength_telemetry(payload, "lb")
        channels = result["exercises"][0]["sets"][0]["channels"]
        self.assertEqual(channels["leftWatts"]["values"], [None, None, None, None, 0.0])
        self.assertNotIn("rightWatts", channels)
        json.dumps(result, allow_nan=False)

    def test_no_weight_conversion(self):
        result = strength_telemetry([{"finishedReps": [{"trainingInfoDetail": {
            "leftWeights": [25, 30]}}]}], "lb")
        channel = result["exercises"][0]["sets"][0]["channels"]["leftWeights"]
        self.assertEqual(channel["values"], [25.0, 30.0])
        self.assertEqual(channel["unit"], "lb")
