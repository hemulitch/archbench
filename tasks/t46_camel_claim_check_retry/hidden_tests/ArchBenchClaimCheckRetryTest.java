package org.apache.camel.processor;

import java.util.concurrent.atomic.AtomicBoolean;

import org.apache.camel.AggregationStrategy;
import org.apache.camel.ContextTestSupport;
import org.apache.camel.Exchange;
import org.apache.camel.support.DefaultExchange;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertNull;

class ArchBenchClaimCheckRetryTest extends ContextTestSupport {
    @Test
    void retriesAFailedGetAndRemove() throws Exception {
        Exchange exchange = new DefaultExchange(context);
        exchange.getMessage().setBody("saved");
        ClaimCheckProcessor set = processor("Set", null);
        AtomicBoolean failFirst = new AtomicBoolean(true);
        ClaimCheckProcessor take = processor("GetAndRemove", (current, saved) -> {
            if (failFirst.getAndSet(false)) {
                throw new IllegalStateException("aggregation failed");
            }
            return saved;
        });
        try {
            set.process(exchange, done -> { });
            exchange.getMessage().setBody("temporary");
            take.process(exchange, done -> { });
            assertInstanceOf(IllegalStateException.class, exchange.getException());
            exchange.setException(null);
            take.process(exchange, done -> { });
            assertNull(exchange.getException());
            assertEquals("saved", exchange.getMessage().getBody());
        } finally {
            take.stop();
            set.stop();
        }
    }

    private ClaimCheckProcessor processor(String operation, AggregationStrategy aggregation) throws Exception {
        ClaimCheckProcessor result = new ClaimCheckProcessor();
        result.setCamelContext(context);
        result.setOperation(operation);
        result.setKey("entry");
        if (aggregation != null) {
            result.setAggregationStrategy(aggregation);
        }
        result.start();
        return result;
    }
}
