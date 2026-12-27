package org.apache.camel.processor;

import java.util.List;

import org.apache.camel.ContextTestSupport;
import org.apache.camel.builder.RouteBuilder;
import org.apache.camel.model.ClaimCheckOperation;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class ArchBenchClaimLifecycleTest extends ContextTestSupport {
    @Test
    void onlySuccessfulRemovalConsumesAClaim() throws Exception {
        template.sendBody("direct:start", "saved");
        assertEquals(List.of("saved", "saved"), bodies("mock:peek"));
        assertEquals(List.of("saved"), bodies("mock:removed"));
        assertEquals(List.of("missing"), bodies("mock:after"));
    }

    private List<String> bodies(String uri) {
        return getMockEndpoint(uri).getExchanges().stream()
                .map(exchange -> exchange.getMessage().getBody(String.class))
                .toList();
    }

    @Override
    protected RouteBuilder createRouteBuilder() {
        return new RouteBuilder() {
            @Override
            public void configure() {
                from("direct:start").claimCheck(ClaimCheckOperation.Set, "k")
                        .setBody(constant("first"))
                        .claimCheck(ClaimCheckOperation.Get, "k").to("mock:peek")
                        .setBody(constant("second"))
                        .claimCheck(ClaimCheckOperation.Get, "k").to("mock:peek")
                        .claimCheck(ClaimCheckOperation.GetAndRemove, "k").to("mock:removed")
                        .setBody(constant("missing"))
                        .claimCheck(ClaimCheckOperation.Get, "k").to("mock:after");
            }
        };
    }
}
