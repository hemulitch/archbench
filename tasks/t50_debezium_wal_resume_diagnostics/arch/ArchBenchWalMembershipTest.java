/*
 * Copyright Debezium Authors.
 *
 * Licensed under the Apache Software License version 2.0, available at http://www.apache.org/licenses/LICENSE-2.0
 */
package io.debezium.connector.postgresql.junit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.junit.jupiter.api.Assertions.fail;

import java.time.Instant;

import org.junit.jupiter.api.Test;

import io.debezium.DebeziumException;
import io.debezium.connector.postgresql.connection.Lsn;
import io.debezium.connector.postgresql.connection.ReplicationMessage;
import io.debezium.connector.postgresql.connection.TransactionMessage;
import io.debezium.connector.postgresql.connection.WalPositionLocator;

class ArchBenchWalMembershipTest {
    @Test
    void replayRecognizesPositionsSeenEarlyInALongSearch() {
        var locator = new WalPositionLocator(Lsn.valueOf(500L), Lsn.valueOf(500L), ReplicationMessage.Operation.COMMIT);
        var row = new ReplicationMessage.NoopMessage(1L, Instant.EPOCH, ReplicationMessage.Operation.INSERT);
        var resume = Lsn.valueOf(600L);
        var commit = new TransactionMessage(ReplicationMessage.Operation.COMMIT, 1L, Instant.EPOCH);
        for (long position = 1; position < 400; position++) {
            assertThat(locator.resumeFromLsn(Lsn.valueOf(position), row)).isEmpty();
        }
        var start = Lsn.valueOf(550L);
        var begin = new TransactionMessage(ReplicationMessage.Operation.BEGIN, 1L, Instant.EPOCH);
        assertThat(locator.resumeFromLsn(start, begin)).isEmpty();
        assertThat(locator.resumeFromLsn(resume, commit)).contains(start);
        locator.enableFiltering();

        try {
            assertThat(locator.skipMessage(Lsn.valueOf(1L))).isTrue();
        } catch (DebeziumException missingKnownPosition) {
            fail("Replay must recognise the first position seen in the location phase", missingKnownPosition);
        }
        assertThatThrownBy(() -> locator.skipMessage(Lsn.valueOf(450L))).isInstanceOf(DebeziumException.class);
        assertThat(locator.skipMessage(start)).isFalse();
    }
}
