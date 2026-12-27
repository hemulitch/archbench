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
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.clients.producer.RoundRobinPartitioner;
import org.apache.kafka.common.TopicPartition;
import org.apache.kafka.common.errors.TimeoutException;
import org.apache.kafka.common.serialization.ByteArraySerializer;
import org.apache.kafka.common.utils.Time;
import org.apache.kafka.common.utils.internals.LogContext;

import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.apache.kafka.streams.internals.StreamsConfigUtils.ProcessingMode.EXACTLY_ONCE_V2;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ArchBenchAmbiguousTransactionTest {
    @SuppressWarnings("removal")
    @Test
    void dirtyCloseDiscardsBothRecordsAndOffsetsAfterCommitTimeout() {
        final var producer = new MockProducer<>(true, new RoundRobinPartitioner(), new ByteArraySerializer(), new ByteArraySerializer());
        final var streams = new StreamsProducer(producer, EXACTLY_ONCE_V2, Time.SYSTEM, new LogContext());
        streams.initTransaction();
        streams.send(new ProducerRecord<>("output", new byte[]{1}), null);
        final var group = new ConsumerGroupMetadata("archbench");
        final var offsets = Map.of(new TopicPartition("input", 0), new OffsetAndMetadata(17L));
        producer.commitTransactionException = new TimeoutException("ambiguous EndTxn");
        assertThrows(TimeoutException.class, () -> streams.commitTransaction(offsets, group));

        assertTrue(producer.transactionInFlight());
        assertFalse(producer.uncommittedOffsets().isEmpty());
        assertFalse(producer.uncommittedRecords().isEmpty());
        streams.abortTransaction();

        assertFalse(producer.transactionInFlight());
        assertTrue(producer.uncommittedOffsets().isEmpty());
        assertTrue(producer.uncommittedRecords().isEmpty());
        assertTrue(producer.history().isEmpty());
        assertTrue(producer.consumerGroupOffsetsHistory().isEmpty());
    }
}
