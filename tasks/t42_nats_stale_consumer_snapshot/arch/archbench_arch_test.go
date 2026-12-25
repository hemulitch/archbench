package server

import "testing"

type staleArchitectureStore struct {
	ConsumerStore
	state *ConsumerState
}

func (s staleArchitectureStore) Update(*ConsumerState) error { return ErrStoreOldUpdate }

func (s staleArchitectureStore) State() (*ConsumerState, error) { return s.state, nil }

func TestArchBenchStaleSnapshotPreservesPending(t *testing.T) {
	stale := &ConsumerState{Delivered: SequencePair{Consumer: 1, Stream: 5}}
	current := &ConsumerState{
		Delivered: SequencePair{Consumer: 3, Stream: 12},
		AckFloor:  SequencePair{Consumer: 2, Stream: 9},
		Pending:   map[uint64]Pending{12: {Sequence: 3, Timestamp: 200}},
	}
	c := &consumer{store: staleArchitectureStore{state: current}}
	c.applyState(current)
	if err := c.setStoreState(stale); err != nil {
		t.Fatal(err)
	}
	if pending, ok := c.pending[12]; !ok || pending.Sequence != 3 || c.asflr != 9 {
		t.Errorf("restored outstanding delivery was altered: pending=%v, floor=%d", c.pending, c.asflr)
	}
}
