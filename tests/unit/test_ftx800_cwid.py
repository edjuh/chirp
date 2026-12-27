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

from chirp import errors, settings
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


class TestFT8900CWID(base.RadioTest):
    VENDOR_MODEL = 'Yaesu_FT-8900'

    def test_ftb8900_edits(self):
        # FTB8900 1.5.2, empty -> TEST12 -> A. The two tails differ.
        image = self.radio.get_mmap()
        image[0xe8] = b'\xff' * 6
        image[0xf1] = b'\x41' * 6
        expected = bytearray(image.get_packed())
        for text, first, second in (
                ('TEST12', '1d0e1c1d0102', '1d0e1c1d0102'),
                ('A', '0affffffffff', '0a4141414141'),
                ('', 'ffffffffffff', '414141414141')):
            tree = self.radio.get_settings()
            tree['arts']['arts_cwid'].value = text
            self.radio.set_settings(tree)
            expected[0xe8:0xee] = bytes.fromhex(first)
            expected[0xf1:0xf7] = bytes.fromhex(second)
            self.assertEqual(expected, image.get_packed())
            saved = self.radio.get_settings()['arts']['arts_cwid']
            self.assertEqual(text, str(saved.value))

    def test_unrelated_text_and_tx(self):
        # The stock image has independent data in the second field.
        image = self.radio.get_mmap()
        original = image.get_packed()
        tree = self.radio.get_settings()
        self.assertFalse(tree['arts']['arts_cwid'].value.get_mutable())
        self.radio.set_settings(tree)
        self.assertEqual(original, image.get_packed())
        expected = bytearray(original)
        for enabled in (True, False):
            tree = self.radio.get_settings()
            tree['arts']['arts_cwid_enable'].value = enabled
            self.radio.set_settings(tree)
            expected[0x43] ^= 0x80
            self.assertEqual(expected, image.get_packed())

    def test_invalid_text(self):
        image = self.radio.get_mmap()
        image[0xe8] = b'\xff' * 6
        image[0xf1] = b'\x41' * 6
        field = self.radio.get_settings()['arts']['arts_cwid']
        for text in ('TEST123', 'TEST 1', 'A/B'):
            with self.assertRaises(settings.InvalidValueError):
                field.value = text

    def test_recheck_layout_before_writing(self):
        image = self.radio.get_mmap()
        image[0xe8] = b'\xff' * 6
        image[0xf1] = b'\x41' * 6
        tree = self.radio.get_settings()
        tree['arts']['arts_cwid'].value = 'TEST12'
        tree['arts']['arts_cwid_enable'].value = True
        image[0xf1] = 0x24
        original = image.get_packed()
        with self.assertRaises(errors.InvalidValueError):
            self.radio.set_settings(tree)
        self.assertEqual(original, image.get_packed())
