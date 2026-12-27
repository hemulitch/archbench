/*
 * Licensed to the Apache Software Foundation (ASF) under one or more
 * contributor license agreements. See the NOTICE file distributed with
 * this work for additional information regarding copyright ownership.
 * The ASF licenses this file to You under the Apache License, Version 2.0
 * (the "License"); you may not use this file except in compliance with
 * the License. You may obtain a copy of the License at
 *
 *    http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
package org.apache.kafka.streams.processor.internals;

import org.apache.kafka.clients.consumer.ConsumerGroupMetadata;
import org.apache.kafka.clients.consumer.OffsetAndMetadata;
import org.apache.kafka.clients.producer.MockProducer;
import org.apache.kafka.clients.producer.RoundRobinPartitioner;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.errors.TimeoutException;
import org.apache.kafka.common.serialization.ByteArraySerializer;
import org.apache.kafka.common.utils.Time;
import org.apache.kafka.common.utils.internals.LogContext;

import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.apache.kafka.streams.internals.StreamsConfigUtils.ProcessingMode.EXACTLY_ONCE_V2;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ArchBenchTransactionDiagnosticsTest {
    @SuppressWarnings("removal")
    @Test
    void namesTheOffsetAndCommitPhases() {
        final var producer = new MockProducer<>(true, new RoundRobinPartitioner(), new ByteArraySerializer(), new ByteArraySerializer());
        final var streams = new StreamsProducer(producer, EXACTLY_ONCE_V2, Time.SYSTEM, new LogContext());
        streams.initTransaction();
        final var group = new ConsumerGroupMetadata("archbench");
        final var offsets = Map.of(new TopicPartition("input", 0), new OffsetAndMetadata(17L));

        final var offsetsTimeout = new TimeoutException("offsets");
        producer.sendOffsetsToTransactionException = offsetsTimeout;
        final var sending = assertThrows(TimeoutException.class, () -> streams.commitTransaction(offsets, group));
        assertTrue(sending.getMessage().contains("sending offsets"));
        assertSame(offsetsTimeout, sending.getCause());

        producer.sendOffsetsToTransactionException = null;
        final var commitTimeout = new TimeoutException("commit");
        producer.commitTransactionException = commitTimeout;
        final var committing = assertThrows(TimeoutException.class, () -> streams.commitTransaction(offsets, group));
        assertTrue(committing.getMessage().contains("committing a transaction"));
        assertSame(commitTimeout, committing.getCause());
    }
}
