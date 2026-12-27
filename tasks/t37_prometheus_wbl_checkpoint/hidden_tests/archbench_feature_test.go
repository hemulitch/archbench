package tsdb

import (
	"path/filepath"
	"testing"

	"github.com/prometheus/prometheus/model/labels"
	"github.com/prometheus/prometheus/tsdb/chunks"
	"github.com/prometheus/prometheus/tsdb/record"
	"github.com/prometheus/prometheus/tsdb/wlog"
	"github.com/prometheus/prometheus/util/compression"
	"github.com/stretchr/testify/require"
)

func TestArchBenchWBLReplayAfterCheckpoint(t *testing.T) {
	dir := t.TempDir()
	series := labels.FromStrings("test", "wbl")
	opts := newTestHeadDefaultOptions(1000, true)
	opts.ChunkDirRoot = dir
	open := func() (*Head, *wlog.WL, *wlog.WL) {
		wal, err := wlog.NewSize(nil, nil, filepath.Join(dir, "wal"), 32768, compression.None)
		require.NoError(t, err)
		wbl, err := wlog.NewSize(nil, nil, filepath.Join(dir, "wbl"), 32768, compression.None)
		require.NoError(t, err)
		head, err := NewHead(nil, nil, wal, wbl, opts, nil)
		require.NoError(t, err)
		return head, wal, wbl
	}
	head, wal, wbl := open()
	var enc record.Encoder
	require.NoError(t, wal.Log(enc.Series([]record.RefSeries{{Ref: 1, Labels: series}, {Ref: 2, Labels: series}}, nil)))
	require.NoError(t, wal.Log(enc.Samples([]record.RefSample{{Ref: 1, T: 200, V: 20}}, nil)))
	require.NoError(t, wbl.Log(enc.Samples([]record.RefSample{{Ref: 2, T: 100, V: 10}}, nil)))
	require.NoError(t, head.Init(0))
	_, err := wal.NextSegment()
	require.NoError(t, err)
	_, err = wlog.Checkpoint(head.logger, wal, 0, 0, head.keepSeriesInWALCheckpoint, 0)
	require.NoError(t, err)
	require.NoError(t, wal.Truncate(1))
	require.NoError(t, head.Close())

	reopened, _, _ := open()
	t.Cleanup(func() { require.NoError(t, reopened.Close()) })
	require.NoError(t, reopened.Init(0))
	q := NewHeadAndOOOQuerier(0, 0, 300, reopened, reopened.oooIso.TrackReadAfter(0), nil)
	defer q.Close()
	result := query(t, q, labels.MustNewMatcher(labels.MatchEqual, "test", "wbl"))
	require.Equal(t, []chunks.Sample{sample{100, 10, nil, nil}, sample{200, 20, nil, nil}}, result[series.String()])
}
