namespace MassTransit.Tests.ReliableMessaging
{
    using System;
    using System.Collections.Generic;
    using System.Reflection;
    using System.Threading.Tasks;
    using global::MassTransit.DependencyInjection;
    using global::MassTransit.Middleware;

    public static class ArchBenchOutboxRecovery
    {
        public static async Task<(int CompletedDeliveries, int ConsumerCalls)> Replay(int messageCount)
        {
            var completed = 0;
            var consumerCalls = 0;
            var messages = new List<OutboxMessageContext>();
            for (var index = 1; index <= messageCount; index++)
            {
                var sequence = (long)index;
                messages.Add(Stub<OutboxMessageContext>(member => member switch
                {
                    "get_SequenceNumber" => sequence,
                    "get_DestinationAddress" => null,
                    "get_MessageId" => Guid.Empty,
                    _ => throw new NotSupportedException(member)
                }));
            }

            var context = Stub<OutboxConsumeContext<Input>>(member => member switch
            {
                "get_IsMessageConsumed" => true,
                "get_IsOutboxDelivered" => false,
                "get_LastSequenceNumber" => 2L,
                "get_ConsumeCompleted" => Task.CompletedTask,
                "LoadOutboxMessages" => Task.FromResult(messages),
                "SetDelivered" => RecordCompletion(),
                _ => throw new NotSupportedException(member)
            });
            var scope = Stub<IConsumeScopeContext<Input>>(member =>
                member == "PushConsumeContext" ? new ScopeHandle() : throw new NotSupportedException(member));
            var consumer = Stub<IPipe<ConsumeContext<Input>>>(member =>
                member == "Send" ? RecordCall() : throw new NotSupportedException(member));
            var pipe = new OutboxMessagePipe<Input>(new OutboxConsumeOptions { MessageDeliveryLimit = 2 }, scope, consumer);
            await pipe.Send(context);
            return (completed, consumerCalls);

            Task RecordCompletion()
            {
                completed++;
                return Task.CompletedTask;
            }

            Task RecordCall()
            {
                consumerCalls++;
                return Task.CompletedTask;
            }
        }

        static T Stub<T>(Func<string, object> handler) where T : class
        {
            var proxy = DispatchProxy.Create<T, OutboxStub>();
            ((OutboxStub)(object)proxy).Handler = handler;
            return proxy;
        }

        public class OutboxStub : DispatchProxy
        {
            public Func<string, object> Handler { get; set; }
            protected override object Invoke(MethodInfo method, object[] arguments) => Handler(method.Name);
        }

        public sealed class Input { }

        sealed class ScopeHandle : IDisposable
        {
            public void Dispose() { }
        }
    }
}
