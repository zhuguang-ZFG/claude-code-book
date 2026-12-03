"""Executable contracts for the deliberately small offline teaching tool."""

from dataclasses import FrozenInstanceError
import unittest

from exercise import Arguments, Registry, Tool, experiment, invoke, run_case, tool_card, validate_arguments


class ContractTests(unittest.TestCase):
    def test_names_aliases_and_collision_are_explicit(self):
        registry = Registry()
        tool = Tool()
        registry.add(tool)
        self.assertIs(registry.resolve("reserve"), registry.resolve("reserve_books"))
        self.assertIsNone(registry.resolve("reserve_book"))
        with self.assertRaises(ValueError):
            registry.add(Tool("new_name", ("reserve",)))
        self.assertIsNone(registry.resolve("new_name"))

    def test_exported_card_is_an_independent_copy(self):
        card = tool_card()
        card["input_schema"]["properties"]["quantity"]["maximum"] = 999
        self.assertEqual(tool_card()["input_schema"]["properties"]["quantity"]["maximum"], 3)
        self.assertTrue(validate_arguments({"book_id": "circuits", "quantity": 4})[1])

    def test_required_and_extra_fields_are_rejected(self):
        for raw in ({"book_id": "circuits"}, {"book_id": "circuits", "quantity": 2, "urgent": True}, []):
            with self.subTest(raw=raw):
                row = invoke("reserve_books", raw)
                self.assertEqual((row["stage"], row["executions"], row["permission_checks"]), ("schema", 0, 0))

    def test_integer_semantics_exclude_string_and_boolean(self):
        for quantity in ("2", True, False, 1.5, float("inf"), float("nan")):
            self.assertTrue(validate_arguments({"book_id": "circuits", "quantity": quantity})[1])
        args, errors = validate_arguments({"book_id": "circuits", "quantity": 2.0})
        self.assertEqual((args, errors), (Arguments("circuits", 2), []))

    def test_declared_quantity_limits_and_book_id_shape(self):
        for raw in ({"book_id": "circuits", "quantity": 0}, {"book_id": "circuits", "quantity": 4}, {"book_id": "", "quantity": 2}):
            self.assertEqual(invoke("reserve_books", raw)["result"]["code"], "schema_error")
        for quantity in (1, 3):
            self.assertTrue(invoke("reserve_books", {"book_id": "circuits", "quantity": quantity})["result"]["ok"])

    def test_unknown_name_stops_before_validation_and_permission(self):
        row = invoke("reserve_book", {"quantity": "bad"})
        self.assertEqual(row["stage"], "lookup")
        self.assertEqual((row["validated_input"], row["permission_checks"], row["executions"], row["inventory"]), (None, 0, 0, 5))

    def test_unknown_book_is_a_separate_business_check(self):
        row = invoke("reserve_books", {"book_id": "missing", "quantity": 2})
        self.assertIsNotNone(row["validated_input"])
        self.assertEqual((row["stage"], row["permission_checks"], row["executions"]), ("business", 0, 0))

    def test_valid_arguments_do_not_imply_permission(self):
        row = run_case("A")
        self.assertEqual(row["canonical_name"], "reserve_books")
        self.assertEqual((row["result"]["code"], row["executions"], row["inventory"], row["reservations"]), ("permission_denied", 0, 5, []))

    def test_permission_does_not_imply_business_success(self):
        row = run_case("D")
        self.assertEqual((row["result"]["code"], row["executions"], row["inventory"], row["reservations"]), ("insufficient_stock", 1, 1, []))
        self.assertEqual(row["display"], "库存不足，未预留")

    def test_approved_arguments_are_immutable_and_not_re_read(self):
        with self.assertRaises(FrozenInstanceError):
            Arguments("circuits", 2).quantity = 3
        row = experiment()["snapshot"]
        self.assertEqual(row["raw_after_policy"]["quantity"], 3)
        self.assertEqual(row["validated_input"], row["permission_input"])
        self.assertEqual(row["permission_input"], row["executed_input"])
        self.assertEqual((row["executed_input"]["quantity"], row["inventory"]), (2, 3))

    def test_normal_output_and_order_are_backed_by_actual_execution(self):
        row = invoke("reserve_books", {"book_id": "circuits", "quantity": 2})
        self.assertEqual((row["executions"], row["inventory"], len(row["reservations"])), (1, 3, 1))
        self.assertEqual([e["kind"] for e in row["events"]], ["received", "resolved", "validated", "business_validated", "permission", "tool_enter", "tool_return", "result"])
        self.assertEqual(row["events"][-2]["output"], row["result"])

    def test_cases_are_repeatable_and_independent(self):
        first = experiment()
        first["examples"]["normal"]["reservations"][0]["quantity"] = 99
        second = experiment()
        self.assertEqual(second, experiment())
        self.assertEqual(second["examples"]["normal"]["reservations"][0]["quantity"], 2)
        self.assertEqual([second["cases"][key]["executions"] for key in "ABCD"], [0, 0, 0, 1])


if __name__ == "__main__":
    unittest.main()
