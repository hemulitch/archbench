package org.apache.camel.processor;

import org.apache.camel.ContextTestSupport;
import org.apache.camel.builder.RouteBuilder;
import org.apache.camel.model.ClaimCheckOperation;
import org.junit.jupiter.api.Test;

class ArchBenchClaimLifecycleTest extends ContextTestSupport {
    @Test
    void onlySuccessfulRemovalConsumesAClaim() throws Exception {
        getMockEndpoint("mock:peek").expectedBodiesReceived("saved", "saved");
        getMockEndpoint("mock:removed").expectedBodiesReceived("saved");
        getMockEndpoint("mock:after").expectedBodiesReceived("missing");
        template.sendBody("direct:start", "saved");
        assertMockEndpointsSatisfied();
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
