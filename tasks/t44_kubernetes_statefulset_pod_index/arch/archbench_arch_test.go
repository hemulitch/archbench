package statefulset

import (
	"context"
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
	// Force normal reconciliation on the base version as well as on both patches.
	replacement.Labels[apps.StatefulSetPodNameLabel] = "stale-name"
	replacement.Labels[apps.PodIndexLabel] = "1"
	ctx := context.Background()
	_, control, objects, _ := newFakeStatefulSetController(ctx, set, replacement)
	if err := objects.podsIndexer.Add(replacement); err != nil {
		t.Fatal(err)
	}
	if err := control.UpdateStatefulPod(ctx, set, replacement.DeepCopy()); err != nil {
		t.Fatal(err)
	}
	updated, err := objects.GetPod(replacement.Namespace, replacement.Name)
	if err != nil {
		t.Fatal(err)
	}
	if index := updated.Labels[apps.PodIndexLabel]; index != "8" || !storageMatches(set, updated) {
		t.Errorf("reconciled pod-index = %q, want 8 with its assigned storage", index)
	}

	if initial.Name != replacement.Name || initial.Spec.Hostname != replacement.Spec.Hostname {
		t.Error("replacing the pod changed its logical identity")
	}
}
