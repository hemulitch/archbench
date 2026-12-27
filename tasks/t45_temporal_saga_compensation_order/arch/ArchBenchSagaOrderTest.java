package io.temporal.workflow;

import static org.junit.Assert.assertEquals;

import io.temporal.client.WorkflowStub;
import io.temporal.testing.WorkflowReplayer;
import io.temporal.testing.internal.SDKTestWorkflowRule;
import java.util.ArrayList;
import java.util.List;
import org.junit.Rule;
import org.junit.Test;

public class ArchBenchSagaOrderTest {
  @Rule
  public SDKTestWorkflowRule rule =
      SDKTestWorkflowRule.newBuilder().setWorkflowTypes(WorkflowImpl.class).build();

  @WorkflowInterface
  public interface Probe {
    @WorkflowMethod
    List<String> run();
  }

  public static class WorkflowImpl implements Probe {
    @Override
    public List<String> run() {
      Saga saga = new Saga(new Saga.Options.Builder().setContinueWithError(true).build());
      List<String> order = new ArrayList<>();
      saga.addCompensation((Functions.Proc) () -> { order.add("release-first"); });
      saga.addCompensation((Functions.Proc) () -> { order.add("release-second"); });
      try {
        Saga.class.getMethod("compensateWithFailures").invoke(saga);
      } catch (NoSuchMethodException absentOnBase) {
        saga.compensate();
      } catch (ReflectiveOperationException e) {
        throw new IllegalStateException(e);
      }
      return order;
    }
  }

  @Test
  public void sagaUnwindsInReverseOrderAndHistoryCanBeReplayed() throws Exception {
    Probe workflow = rule.newWorkflowStubTimeoutOptions(Probe.class);
    assertEquals(java.util.Arrays.asList("release-second", "release-first"), workflow.run());
    String id = WorkflowStub.fromTyped(workflow).getExecution().getWorkflowId();
    WorkflowReplayer.replayWorkflowExecution(rule.getWorkflowClient().fetchHistory(id), WorkflowImpl.class);
  }
}
