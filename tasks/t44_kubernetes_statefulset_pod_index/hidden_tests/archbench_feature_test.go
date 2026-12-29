package statefulset

import (
	"context"
	"fmt"
	"testing"

	apps "k8s.io/api/apps/v1"
)

func TestArchBenchRepairsPodIndex(t *testing.T) {
	for _, start := range []int32{0, 7} {
		t.Run(fmt.Sprintf("start=%d", start), func(t *testing.T) {
			ctx := context.Background()
			set := newStatefulSet(3)
			set.Spec.Ordinals = &apps.StatefulSetOrdinals{Start: start}
			for _, wrong := range []string{"", "17"} {
				pod := newStatefulSetPod(set, int(start)+1)
				initialIndex := pod.Labels[apps.PodIndexLabel]
				pod.Labels[apps.PodIndexLabel] = wrong
				_, control, objects, _ := newFakeStatefulSetController(ctx, set, pod)
				if err := objects.podsIndexer.Add(pod); err != nil {
					t.Fatal(err)
				}
				if err := control.UpdateStatefulPod(ctx, set, pod.DeepCopy()); err != nil {
					t.Fatal(err)
				}
				updated, err := objects.GetPod(pod.Namespace, pod.Name)
				if err != nil {
					t.Fatal(err)
				}
				if got := updated.Labels[apps.PodIndexLabel]; got != initialIndex || !identityMatches(set, updated) {
					t.Errorf("repair of %q persisted pod-index %q, want %q", wrong, got, initialIndex)
				}
			}
		})
	}
}
