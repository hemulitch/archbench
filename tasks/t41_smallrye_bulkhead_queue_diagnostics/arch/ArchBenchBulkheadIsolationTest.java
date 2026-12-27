package io.smallrye.faulttolerance.core.bulkhead;

import static io.smallrye.faulttolerance.core.FaultToleranceContextUtil.async;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.fail;

import org.eclipse.microprofile.faulttolerance.exceptions.BulkheadException;
import org.junit.jupiter.api.Test;

import io.smallrye.faulttolerance.core.Completer;
import io.smallrye.faulttolerance.core.Future;

class ArchBenchBulkheadIsolationTest {
    @Test
    void fullFirstBulkheadDoesNotTakeSecondBulkheadsPermits() throws Throwable {
        Completer<String> held = Completer.create();
        Bulkhead<String> first = new Bulkhead<>(ctx -> held.future(), "first", 1, 1, false);
        Bulkhead<String> second = new Bulkhead<>(ctx -> Future.of("second response"), "second", 1, 1, false);
        try {
            first.apply(async(null));
            first.apply(async(null));
            try {
                assertEquals("second response", second.apply(async(null)).awaitBlocking());
            } catch (BulkheadException rejected) {
                fail("A distinct bulkhead must accept the request", rejected);
            }
        } finally {
            held.complete("done");
        }
    }
}
