namespace MassTransit.Tests.ReliableMessaging
{
    using System.Threading.Tasks;
    using NUnit.Framework;

    [TestFixture]
    public class ArchBenchOutboxReentryTest
    {
        [Test]
        public async Task ResumingAConsumedInputNeverRunsItsConsumerAgain()
        {
            var recovery = new ArchBenchOutboxRecovery(2);
            await recovery.Replay();
            Assert.That(recovery.ConsumerCalls, Is.Zero);
        }
    }
}
