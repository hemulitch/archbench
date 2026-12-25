package io.temporal.workflow;

import static org.junit.Assert.assertEquals;

import io.temporal.testing.internal.SDKTestWorkflowRule;
import java.lang.reflect.InvocationTargetException;
import org.junit.Rule;
import org.junit.Test;

public class ArchBenchSagaFailuresTest {
  @Rule
  public SDKTestWorkflowRule rule =
      SDKTestWorkflowRule.newBuilder().setWorkflowTypes(WorkflowImpl.class).build();

  @WorkflowInterface
  public interface Probe {
    @WorkflowMethod
    int run();
  }

  public static class WorkflowImpl implements Probe {
    @Override
    public int run() {
      Saga saga = new Saga(new Saga.Options.Builder().setContinueWithError(true).build());
      saga.addCompensation((Functions.Proc) () -> { throw new IllegalStateException("first"); });
      saga.addCompensation((Functions.Proc) () -> { throw new IllegalStateException("second"); });
      try {
        Saga.class.getMethod("compensateWithFailures").invoke(saga);
        return 0;
      } catch (InvocationTargetException e) {
        if (e.getCause() instanceof Saga.CompensationException) {
          return 1 + e.getCause().getSuppressed().length;
        }
        return -1;
      } catch (ReflectiveOperationException e) {
        return -1;
      }
    }
  }

  @Test
  public void continuesAndReportsBothFailures() {
    assertEquals(2, rule.newWorkflowStubTimeoutOptions(Probe.class).run());
  }
}
