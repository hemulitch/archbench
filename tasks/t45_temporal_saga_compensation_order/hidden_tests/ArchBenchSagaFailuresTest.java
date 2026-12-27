package io.temporal.workflow;

import static org.junit.Assert.assertEquals;

import io.temporal.testing.internal.SDKTestWorkflowRule;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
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
    List<String> run();
  }

  public static class WorkflowImpl implements Probe {
    @Override
    public List<String> run() {
      Saga saga = new Saga(new Saga.Options.Builder().setContinueWithError(true).build());
      List<IllegalStateException> failures = new ArrayList<>();
      for (String label : Arrays.asList("first", "second", "third")) {
        IllegalStateException failure = new IllegalStateException(label);
        saga.addCompensation((Functions.Proc) () -> {
          failures.add(failure);
          throw failure;
        });
      }
      try {
        Saga.class.getMethod("compensateWithFailures").invoke(saga);
        return Collections.singletonList("returned without reporting failures");
      } catch (InvocationTargetException e) {
        if (!(e.getCause() instanceof Saga.CompensationException)) {
          return Collections.singletonList("wrong exception type");
        }
        Throwable report = e.getCause();
        Throwable[] suppressed = report.getSuppressed();
        if (failures.size() != 3 || report.getCause() != failures.get(0)
            || suppressed.length != 2 || suppressed[0] != failures.get(1)
            || suppressed[1] != failures.get(2)) {
          return Collections.singletonList("cause and suppressed exceptions must preserve execution order and identity");
        }
        List<String> messages = new ArrayList<>();
        messages.add(report.getCause().getMessage());
        for (Throwable failure : suppressed) {
          messages.add(failure.getMessage());
        }
        Collections.sort(messages);
        return messages;
      } catch (ReflectiveOperationException e) {
        return Collections.singletonList("compensateWithFailures was not available");
      }
    }
  }

  @Test
  public void continuesAndReportsFailuresInExecutionOrder() {
    assertEquals(Arrays.asList("first", "second", "third"), rule.newWorkflowStubTimeoutOptions(Probe.class).run());
  }
}
