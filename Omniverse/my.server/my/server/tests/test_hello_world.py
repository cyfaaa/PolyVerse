import omni.kit.test
import omni.kit.ui_test as ui_test
import unittest.mock as mock

# Assume this is the module where ServerExtension resides
import company.server.extension

class Test(omni.kit.test.AsyncTestCase):
    async def setUp(self):
        # Create an instance of the ServerExtension
        self.server_extension = company.server.extension.ServerExtension()
        self.server_extension.on_startup(1)  # Pass a mock extension ID

        # Mock asyncio.sleep to speed up tests
        self.sleep_patch = mock.patch('asyncio.sleep', return_value=None)
        self.sleep_patch.start()

    async def tearDown(self):
        self.server_extension.on_shutdown()
        self.sleep_patch.stop()

    @omni.kit.test.omni_test_registry(guid="f898a949-bacc-41f5-be56-b4eb8923f54e")
    async def test_server_ui_interaction(self):
        # Mock the server's handle_request method to simulate receiving data
        with mock.patch('company.server.extension.ServerExtension.handle_request', new=mock.AsyncMock()) as mocked_method:
            # Simulate receiving data
            mocked_method.return_value = web.Response(text="Data has been received")
            # Normally, you'd invoke something that triggers handle_request
            # For this example, let's manually update the UI as if data was received
            await self.server_extension.update_ui("Data received: {'info': 'sample data'}")

            # Check if the UI has updated
            label = ui_test.find("Server Extension//Frame/**/Label[*]")
            self.assertEqual(label.widget.text, "Data received: {'info': 'sample data'}")

    @omni.kit.test.omni_test_registry(guid="4626d574-659f-4a85-8958-9fa8588fbce3")
    async def test_window_button(self):
        # Find a label in our window
        label = ui_test.find("My Window//Frame/**/Label[*]")

        # Find buttons in our window
        add_button = ui_test.find("My Window//Frame/**/Button[*].text=='Add'")
        reset_button = ui_test.find("My Window//Frame/**/Button[*].text=='Reset'")

        # Click reset button
        await reset_button.click()
        self.assertEqual(label.widget.text, "empty")

        await add_button.click()
        self.assertEqual(label.widget.text, "count: 1")

        await add_button.click()
        self.assertEqual(label.widget.text, "count: 2")
