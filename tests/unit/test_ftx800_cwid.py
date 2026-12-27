# Copyright 2026 CHIRP contributors
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

from chirp import settings
from chirp.drivers import ft7800  # noqa: F401
from tests.unit import base


class TestFT8800CWID(base.RadioTest):
    VENDOR_MODEL = 'Yaesu_FT-8800'

    def test_cwid(self):
        image = self.parent.get_mmap()
        original = image.get_packed()
        for text, raw in [('TEST12', '1d0e1c1d0102'), ('A', '0affffffffff'),
                          ('', 'ffffffffffff')]:
            tree = self.parent.get_settings()
            tree['arts']['arts_cwid'].value = text
            self.parent.set_settings(tree)
            expected = original[:0x48] + bytes.fromhex(raw) + original[0x4e:]
            self.assertEqual(expected, image.get_packed())
            saved = self.parent.get_settings()['arts']['arts_cwid']
            self.assertEqual(text, str(saved.value))

    def test_invalid_cwid(self):
        cwid = self.parent.get_settings()['arts']['arts_cwid']
        for text in ('TEST123', 'A B', 'ABC!', 'A/B', 'lower'):
            with self.subTest(text=text), self.assertRaises(
                    settings.InvalidValueError):
                cwid.value = text
