package statefulset

import (
	"testing"

	apps "k8s.io/api/apps/v1"
)

func TestArchBenchStableAbsolutePodIndex(t *testing.T) {
	set := newStatefulSet(2)
	set.Spec.Ordinals = &apps.StatefulSetOrdinals{Start: 7}
	initial := newStatefulSetPod(set, 8)
	replacement := newStatefulSetPod(set, 8)
	if len(initial.Spec.Volumes) == 0 || !storageMatches(set, initial) || !storageMatches(set, replacement) {
		t.Fatal("expected both objects to attach to their assigned persistent volumes")
	}
	if index := replacement.Labels[apps.PodIndexLabel]; index != "8" {
		t.Errorf("replacement %s has pod-index %q, want 8", replacement.Name, index)
	}
	if initial.Name != replacement.Name || initial.Spec.Hostname != replacement.Spec.Hostname {
		t.Error("replacing the pod changed its logical identity")
	}
}
