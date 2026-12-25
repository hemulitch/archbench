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
            var recovery = await ArchBenchOutboxRecovery.Replay(2);
            Assert.That(recovery.ConsumerCalls, Is.Zero);
        }
    }
}
