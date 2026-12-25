package org.apache.avro.generic;

import static org.junit.Assert.assertEquals;

import java.io.ByteArrayOutputStream;

import org.apache.avro.Schema;
import org.apache.avro.io.BinaryEncoder;
import org.apache.avro.io.DecoderFactory;
import org.apache.avro.io.EncoderFactory;
import org.junit.Test;

public class TestArchBenchFastSchemaChange {
  @Test
  public void subsequentReadsUseTheNewExpectedFieldName() throws Exception {
    Schema writer = new Schema.Parser()
        .parse("{\"type\":\"record\",\"name\":\"Item\",\"fields\":[{\"name\":\"label\",\"type\":\"string\"}]}");
    Schema renamed = new Schema.Parser().parse("{\"type\":\"record\",\"name\":\"Item\",\"fields\":["
        + "{\"name\":\"title\",\"type\":\"string\",\"aliases\":[\"label\"]}]}");
    GenericData data = new GenericData();
    data.setFastReaderEnabled(true);
    GenericDatumReader<GenericRecord> reader = new GenericDatumReader<>(writer, writer, data);

    ByteArrayOutputStream output = new ByteArrayOutputStream();
    BinaryEncoder encoder = EncoderFactory.get().binaryEncoder(output, null);
    encoder.writeString("first");
    encoder.writeString("second");
    encoder.flush();

    org.apache.avro.io.BinaryDecoder decoder = DecoderFactory.get().binaryDecoder(output.toByteArray(), null);
    assertEquals("first", reader.read(null, decoder).get("label").toString());
    reader.setExpected(renamed);
    GenericRecord record = reader.read(null, decoder);
    assertEquals(renamed, record.getSchema());
    assertEquals("second", record.get("title").toString());
  }
}
