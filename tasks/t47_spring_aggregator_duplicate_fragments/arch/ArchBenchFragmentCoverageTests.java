package org.springframework.integration.aggregator;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import org.springframework.integration.store.SimpleMessageGroup;
import org.springframework.integration.support.MessageBuilder;
import org.springframework.messaging.Message;

import static org.junit.jupiter.api.Assertions.assertFalse;

class ArchBenchFragmentCoverageTests {

	@Test
	void repeatedPartsDoNotStandInForAMissingPosition() {
		List<Message<?>> stored = new ArrayList<>();
		for (int sequence : new int[] {1, 1, 1, 3}) {
			stored.add(MessageBuilder.withPayload("part-" + sequence)
					.setSequenceNumber(sequence).setSequenceSize(3).build());
		}
		SimpleMessageGroup group = new SimpleMessageGroup(stored, List.of(), "group", 0, false, true);
		assertFalse(new SequenceSizeReleaseStrategy().canRelease(group));
	}

}
