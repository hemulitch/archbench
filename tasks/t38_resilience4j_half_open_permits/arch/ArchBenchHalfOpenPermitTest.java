package io.github.resilience4j.circuitbreaker;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;

import org.junit.jupiter.api.Test;

class ArchBenchHalfOpenPermitTest {
    @Test
    void transitionCallConsumesTheOnlyProbePermit() {
        Instant origin = Instant.parse("2025-01-01T00:00:00Z");
        Clock clock = mock(Clock.class);
        when(clock.instant()).thenReturn(origin);
        CircuitBreaker breaker = CircuitBreaker.of("single-probe",
            CircuitBreakerConfig.custom().clock(clock)
                .waitDurationInOpenState(Duration.ofSeconds(1))
                .permittedNumberOfCallsInHalfOpenState(1).build());
        breaker.transitionToOpenState();
        assertFalse(breaker.tryAcquirePermission());

        when(clock.instant()).thenReturn(origin.plusMillis(1001));
        int permits = 0;
        for (int attempt = 0; attempt < 4; attempt++) {
            if (breaker.tryAcquirePermission()) {
                permits++;
            }
        }
        assertEquals(CircuitBreaker.State.HALF_OPEN, breaker.getState());
        assertEquals(1, permits);
    }
}
