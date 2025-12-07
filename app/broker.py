from nats import NATS


class Broker:
    def __init__(self, subject):
        self.url = "nats://127.0.0.1:4222"
        self.nats_client = NATS()
        self.subject = subject

    async def connect_nats(self):

        try:
            await self.nats_client.connect(self.url)
        except TimeoutError:
            print("cannot connect nats")

    async def close_nats(self):
        if self.nats_client and self.nats_client.is_connected:
            await self.nats_client.close()

    async def publish_task(self, message):
        await self.nats_client.publish(self.subject, str(message).encode())

    async def subscribe(self, func):
        await self.nats_client.subscribe(self.subject, cb=func)
