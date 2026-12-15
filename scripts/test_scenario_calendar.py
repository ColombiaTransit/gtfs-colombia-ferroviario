import unittest
from datetime import date
from scenario_calendar import recurring_zero_dates
POLICY={"fixed_month_days":[[1,1],[12,25]],"easter_offsets_days":[-3,-2]}
class CalendarTests(unittest.TestCase):
    def test_december_march(self):
        self.assertEqual(list(recurring_zero_dates(date(2026,12,15),date(2027,3,15),POLICY)),[date(2026,12,25),date(2027,1,1)])
    def test_easter_2027(self):
        self.assertEqual(list(recurring_zero_dates(date(2027,3,1),date(2027,5,1),POLICY)),[date(2027,3,25),date(2027,3,26)])
    def test_inclusive(self):
        self.assertEqual(list(recurring_zero_dates(date(2027,1,1),date(2027,1,1),POLICY)),[date(2027,1,1)])
if __name__=="__main__":unittest.main()
