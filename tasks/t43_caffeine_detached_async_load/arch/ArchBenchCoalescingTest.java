package com.github.benmanes.caffeine.cache;

import static org.testng.Assert.assertEquals;

import java.lang.reflect.Method;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.Executor;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.BiFunction;

import org.testng.annotations.Test;

public final class ArchBenchCoalescingTest {
  @Test
  public void overlappingReadsShareOneLoad() throws Exception {
    AsyncCache<String, Integer> cache = Caffeine.newBuilder().buildAsync();
    Method method;
    try {
      method = AsyncCache.class.getMethod("getDetached", Object.class, BiFunction.class);
    } catch (NoSuchMethodException absentOnBase) {
      method = AsyncCache.class.getMethod("get", Object.class, BiFunction.class);
    }
    var count = new AtomicInteger();
    var pending = new CompletableFuture<Integer>();
    BiFunction<String, Executor, CompletableFuture<Integer>> loader = (key, executor) -> {
      count.incrementAndGet();
      return pending;
    };

    var first = (CompletableFuture<?>) method.invoke(cache, "key", loader);
    var second = (CompletableFuture<?>) method.invoke(cache, "key", loader);
    assertEquals(count.get(), 1);
    pending.complete(7);
    assertEquals(first.join(), 7);
    assertEquals(second.join(), 7);
  }
}
