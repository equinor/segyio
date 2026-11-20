import tempfile
import numpy as np
import pytest
import segyio

# requires Python >3.12


def test_reading_past_4GB():
    # reading from position that can't be stored as 32 bit int
    with tempfile.NamedTemporaryFile(delete_on_close=False) as temp_file:
        temp_path = temp_file.name

        # each trace is 4 bytes * 250 samples = 1000 bytes
        # 5 million traces = 5 GB
        fmt = segyio.SegySampleFormat.IEEE_FLOAT_4_BYTE
        nsamples = 250
        trace_count = 5000000

        spec = segyio.spec()
        spec.format = fmt
        spec.samples = range(nsamples)
        spec.tracecount = trace_count

        zero_trace = np.zeros(nsamples, dtype=np.float32)
        last_trace = np.arange(1, nsamples + 1, dtype=np.float32)

        with segyio.create(temp_path, spec) as f:
            for i in range(trace_count - 1):
                f.trace[i] = zero_trace

            f.trace[trace_count - 1] = last_trace

        with segyio.open(temp_path, "r", strict=False) as f:
            assert np.array_equal(f.trace[trace_count - 1], last_trace)


@pytest.mark.parametrize("fmt, dtype, ext_samples", [
    # 1073741764 * 4 = 2^32 - 240, which is -240 if the int32 product wraps
    (segyio.SegySampleFormat.IBM_FLOAT_4_BYTE, np.float32, 1073741764),
    # 536870913 * 8 = 2^32 + 8, which is 8 if the int32 product wraps. That
    # is a valid size, and matches the one sample the file really has
    (segyio.SegySampleFormat.IEEE_FLOAT_8_BYTE, np.float64, 536870913),
])
def test_overflow_on_open(tmp_path, fmt, dtype, ext_samples):
    """Test that opening a file where the trace size (samples * elemsize)
    does not fit in an int32 fails gracefully.
    Creates a file with:
    - SAMPLES = 0 (triggers use of EXT_SAMPLES)
    - EXT_SAMPLES = ext_samples
    """

    temp_path = tmp_path / "overflow.sgy"

    spec = segyio.spec()
    spec.format = fmt
    spec.samples = range(1)
    spec.tracecount = 1

    with segyio.create(str(temp_path), spec) as f:
        f.trace[0] = np.array([0.0], dtype=dtype)

        f.bin[segyio.BinField.Samples] = 0
        f.bin[segyio.BinField.ExtSamples] = ext_samples

    with pytest.raises(RuntimeError, match="trace count inconsistent with file size"):
        segyio.open(str(temp_path), ignore_geometry=True)
