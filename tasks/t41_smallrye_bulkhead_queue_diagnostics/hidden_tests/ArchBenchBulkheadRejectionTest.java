package io.smallrye.faulttolerance.core.bulkhead;

import static io.smallrye.faulttolerance.core.FaultToleranceContextUtil.async;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.eclipse.microprofile.faulttolerance.exceptions.BulkheadException;
import org.junit.jupiter.api.Test;

import io.smallrye.faulttolerance.core.Completer;
import io.smallrye.faulttolerance.core.Future;

class ArchBenchBulkheadRejectionTest {
    @Test
    void rejectionIncludesThePendingCount() {
        Completer<String> held = Completer.create();
        Bulkhead<String> bulkhead = new Bulkhead<>(ctx -> held.future(), "primary", 1, 1, false);
        try {
            bulkhead.apply(async(null));
            bulkhead.apply(async(null));
            Future<String> rejected = bulkhead.apply(async(null));
            BulkheadException failure = assertThrows(BulkheadException.class, rejected::awaitBlocking);
            assertTrue(failure.getMessage().contains("(queued=1)"), failure.getMessage());
        } finally {
            held.complete("done");
        }
    }
}
