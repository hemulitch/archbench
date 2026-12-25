package io.github.resilience4j.circuitbreaker;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;

import org.junit.jupiter.api.Test;

class ArchBenchOpenWindowTest {
    @Test
    void permitsTheFirstProbeAtTheExactDeadline() {
        Instant origin = Instant.parse("2025-01-01T00:00:00Z");
        Clock clock = mock(Clock.class);
        when(clock.instant()).thenReturn(origin);
        CircuitBreaker breaker = CircuitBreaker.of("boundary",
            CircuitBreakerConfig.custom().clock(clock)
                .waitDurationInOpenState(Duration.ofSeconds(2)).build());
        breaker.transitionToOpenState();
        when(clock.instant()).thenReturn(origin.plusSeconds(2));

        assertTrue(breaker.tryAcquirePermission());
        assertEquals(CircuitBreaker.State.HALF_OPEN, breaker.getState());
    }
}
