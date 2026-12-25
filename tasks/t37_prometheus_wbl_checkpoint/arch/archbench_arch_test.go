package tsdb

import (
	"path/filepath"
	"testing"

	"github.com/prometheus/prometheus/model/labels"
	"github.com/prometheus/prometheus/tsdb/record"
	"github.com/prometheus/prometheus/tsdb/wlog"
	"github.com/prometheus/prometheus/util/compression"
	"github.com/stretchr/testify/require"
)

func TestArchBenchWBLDoesNotKeepUnusedAlias(t *testing.T) {
	dir := t.TempDir()
	wal, err := wlog.NewSize(nil, nil, filepath.Join(dir, "wal"), 32768, compression.None)
	require.NoError(t, err)
	wbl, err := wlog.NewSize(nil, nil, filepath.Join(dir, "wbl"), 32768, compression.None)
	require.NoError(t, err)
	opts := newTestHeadDefaultOptions(1000, true)
	opts.ChunkDirRoot = dir
	head, err := NewHead(nil, nil, wal, wbl, opts, nil)
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, head.Close()) })

	var enc record.Encoder
	series := labels.FromStrings("test", "unused-alias")
	require.NoError(t, wal.Log(enc.Series([]record.RefSeries{{Ref: 1, Labels: series}, {Ref: 2, Labels: series}}, nil)))
	require.NoError(t, wal.Log(enc.Samples([]record.RefSample{{Ref: 1, T: 200, V: 20}}, nil)))
	require.NoError(t, wbl.Log(enc.Samples([]record.RefSample{{Ref: 1, T: 100, V: 10}}, nil)))
	require.NoError(t, head.Init(0))
	require.False(t, head.keepSeriesInWALCheckpoint(2, 0))
}
