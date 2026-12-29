"""Copy up to five inlines, five crosslines and the first 50 samples.

The optional starts are zero-based positions, not survey line numbers.
This example assumes a regular cube with standard trace headers.
"""

import argparse
from itertools import islice
from pathlib import Path

import numpy as np
import segyio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('destination')
    parser.add_argument('iline_start', nargs='?', type=int, default=0)
    parser.add_argument('xline_start', nargs='?', type=int, default=0)
    args = parser.parse_args()
    dest = Path(args.destination)
    if dest.exists() and dest.samefile(args.source):
        parser.error("the destination must be different from the source")

    with segyio.open(args.source) as src:
        i, x = args.iline_start, args.xline_start
        if not (0 <= i < len(src.ilines) and 0 <= x < len(src.xlines)):
            parser.error("start positions must be inside the survey")
        if src.traceheader_count != 1:
            parser.error("this example requires one standard header per trace")

        spec = segyio.tools.metadata(src)
        spec.ilines = src.ilines[i:i + 5]
        spec.xlines = src.xlines[x:x + 5]
        spec.samples = src.samples[:50]
        count = len(spec.samples)

        with segyio.create(args.destination, spec) as dst:
            for n in range(1 + src.ext_headers):
                dst.text[n] = src.text[n]

            dst.bin = src.bin
            dst.bin[segyio.BinField.Samples] = count
            if src.bin[segyio.BinField.SEGYRevision] >= 2:
                dst.bin[segyio.BinField.ExtSamples] = 0
                dst.bin[segyio.BinField.NrTracesInStream] = dst.tracecount

            # Select the same crosslines in the headers and data. Truncate
            # each trace before writing, not the flattened line.
            for il in spec.ilines:
                for offset in spec.offsets:
                    headers = src.header.iline[il, offset]
                    dst.header.iline[il, offset] = islice(headers, x, x + 5)
                    traces = src.iline[il, offset][x:x + 5, :count]
                    dst.iline[il, offset] = np.ascontiguousarray(traces)
            dst.header = {segyio.TraceField.TRACE_SAMPLE_COUNT: count}


if __name__ == '__main__':
    main()
