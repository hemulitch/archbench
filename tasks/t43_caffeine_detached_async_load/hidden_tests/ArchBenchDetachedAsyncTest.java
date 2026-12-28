package com.github.benmanes.caffeine.cache;

import static org.testng.Assert.assertEquals;
import static org.testng.Assert.assertFalse;
import static org.testng.Assert.assertTrue;

import java.lang.reflect.Method;
import java.util.Objects;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.Executor;
import java.util.function.BiFunction;

import org.testng.annotations.Test;

public final class ArchBenchDetachedAsyncTest {
  @Test
  public void cancelsTheCallerWithoutCancellingTheCachedResult() throws Exception {
    AsyncCache<String, Integer> cache = Caffeine.newBuilder().buildAsync();
    var pending = new CompletableFuture<Integer>();
    BiFunction<String, Executor, CompletableFuture<Integer>> loader = (key, executor) -> pending;

    Method method;
    try {
      method = AsyncCache.class.getMethod("getDetached", Object.class, BiFunction.class);
    } catch (NoSuchMethodException absent) {
      throw new AssertionError("AsyncCache.getDetached is missing", absent);
    }
    var client = (CompletableFuture<?>) method.invoke(cache, "key", loader);
    assertTrue(client.cancel(false));
    assertFalse(pending.isCancelled());
    pending.complete(7);
    assertEquals(Objects.requireNonNull(cache.getIfPresent("key")).join().intValue(), 7);
  }
}
