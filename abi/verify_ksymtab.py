#!/usr/bin/env python3
#
# Copyright (C) 2023 The Android Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""Verify every symbol in the KMI symbol list is exported in ksymtab.

Verifies that all symbols specified in the combined KMI symbol list
(--raw-kmi-symbol-list) are exported in the generated Module.symvers
(--symvers-file) by one of the objects listed in --objects (defaulting
to vmlinux).

This is a one-sided subset check (listed <= exported): with GKI modules,
even a trimmed build retains additional internal symbols imported by
in-tree modules (and `.no_trim_symbol` entries), so the two sets are not
expected to match 1-1. Running this validation at build time catches
stale or missing symbol list entries that could cause unsigned module
loading to fail at runtime; checking that unsigned modules only import
listed symbols is performed separately by
check_buildtime_symbol_protection.py.
"""

import argparse
import os
import sys

import symbol_extraction


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument(
      "--raw-kmi-symbol-list",
      required=True,
      help="KMI symbol list",
  )

  parser.add_argument(
      "--symvers-file",
      required=True,
      help="symvers file to extract ksymtab information (e.g. Module.symvers)",
  )

  parser.add_argument(
      "--objects",
      nargs="*",
      default=["vmlinux"],
      help="Kernel binaries to consider for ksymtab verification",
  )

  args = parser.parse_args()

  # Parse Module.symvers, and ignore non-exported and vendor-specific symbols
  ksymtab_symbols = []
  with open(args.symvers_file) as symvers_file:
    for line in symvers_file:
      _, symbol, object, export_type = line.strip().split("\t", maxsplit=3)
      if export_type.startswith("EXPORT_SYMBOL") and object in args.objects:
        ksymtab_symbols.append(symbol)

  # List of symbols defined in the raw_kmi_symbol_list
  kmi_symbols = symbol_extraction.read_symbol_list(args.raw_kmi_symbol_list)

  # Set difference to get elements in symbol list but not in ksymtab
  missing_ksymtab_symbols = set(kmi_symbols) - set(ksymtab_symbols)
  if missing_ksymtab_symbols:
    print("Symbols missing from the ksymtab:", file=sys.stderr)
    for symbol in sorted(missing_ksymtab_symbols):
      print(f"  {symbol}", file=sys.stderr)
    return 1

  return 0


if __name__ == "__main__":
  sys.exit(main())
