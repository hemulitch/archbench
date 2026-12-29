namespace MassTransit.Tests.ReliableMessaging
{
    using System.Threading.Tasks;
    using NUnit.Framework;

    [TestFixture]
    public class ArchBenchOutboxPageTest
    {
        [Test]
        public async Task CompletesOnlyWhenTheLastPageFitsTheLimit()
        {
            var exact = new ArchBenchOutboxRecovery(2);
            await exact.Replay();
            Assert.That(exact.Sent, Is.EqualTo(new long[] { 3, 4 }));
            Assert.That(exact.Checkpoints, Is.EqualTo(new long[] { 3, 4 }));
            Assert.That(exact.LoadedAfter, Is.EqualTo(new long[] { 2 }));
            Assert.That(exact.CompletedDeliveries, Is.EqualTo(1));

            var overflow = new ArchBenchOutboxRecovery(3);
            await overflow.Replay();
            Assert.That(overflow.Sent, Is.EqualTo(new long[] { 3, 4 }));
            Assert.That(overflow.Checkpoints, Is.EqualTo(new long[] { 3, 4 }));
            Assert.That(overflow.CompletedDeliveries, Is.Zero);

            await overflow.Replay();
            Assert.That(overflow.LoadedAfter, Is.EqualTo(new long[] { 2, 4 }));
            Assert.That(overflow.Sent, Is.EqualTo(new long[] { 3, 4, 5 }));
            Assert.That(overflow.Checkpoints, Is.EqualTo(new long[] { 3, 4, 5 }));
            Assert.That(overflow.CompletedDeliveries, Is.EqualTo(1));
        }
    }
}
