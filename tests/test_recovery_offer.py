import unittest
from datetime import datetime

from recovery_sections import load_stores, trial_offer


class TrialOfferTests(unittest.TestCase):
    def test_store_offer_on_each_side_of_the_japan_time_cutoff(self):
        stores = [None, *load_stores()]
        for instant, motoyawata_price in (
            ('2026-11-29T14:59:59.999999+00:00', 1000),
            ('2026-11-29T15:00:00+00:00', 2000),
            ('2026-12-29T00:00:00+09:00', 2000),
        ):
            for store in stores:
                slug = store['slug'] if store else 'home'
                with self.subTest(store=slug, instant=instant):
                    expected_price = motoyawata_price if slug == 'motoyawata' else 2000
                    offer = trial_offer(store, datetime.fromisoformat(instant))
                    self.assertEqual(offer['trial_price'], expected_price)
                    self.assertEqual(
                        offer['deadline'],
                        '2026-11-30' if expected_price == 1000 else '2026-12-28',
                    )


if __name__ == '__main__':
    unittest.main()
