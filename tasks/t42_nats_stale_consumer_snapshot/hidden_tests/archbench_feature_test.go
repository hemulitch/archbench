package server

import (
	"errors"
	"testing"
)

type staleFeatureStore struct {
	ConsumerStore
	state *ConsumerState
	err   error
}

func (s staleFeatureStore) Update(*ConsumerState) error { return ErrStoreOldUpdate }

func (s staleFeatureStore) State() (*ConsumerState, error) { return s.state, s.err }

func TestArchBenchStaleSnapshotRefresh(t *testing.T) {
	old := &ConsumerState{Delivered: SequencePair{Consumer: 1, Stream: 5}}
	newer := &ConsumerState{
		Delivered: SequencePair{Consumer: 3, Stream: 12},
		AckFloor:  SequencePair{Consumer: 2, Stream: 9},
	}
	c := &consumer{store: staleFeatureStore{state: newer}, sseq: 6, dseq: 2}
	if err := c.setStoreState(old); err != nil {
		t.Fatal(err)
	}
	if c.sseq != 13 || c.dseq != 4 || c.asflr != 9 || c.adflr != 2 {
		t.Errorf("consumer did not refresh position from store: %d %d %d %d",
			c.sseq, c.dseq, c.asflr, c.adflr)
	}
	readErr := errors.New("unavailable persisted consumer state")
	c.store = staleFeatureStore{err: readErr}
	if err := c.setStoreState(old); !errors.Is(err, readErr) {
		t.Errorf("read failure = %v, want %v", err, readErr)
	}
}
