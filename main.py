import asyncio, json, os, sys

import decky

sys.path.insert(0, os.path.join(decky.DECKY_PLUGIN_DIR, "py_modules"))
import kdc  # noqa: E402

SETTINGS = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json")


class Plugin:
    async def _main(self):
        try:
            with open(SETTINGS) as f:
                self.enabled = json.load(f).get("enabled") is True
        except (OSError, ValueError):
            self.enabled = False
        self.lock = asyncio.Lock()
        self.error = ""
        self.worker = asyncio.create_task(self._keep())

    async def _unload(self):
        self.worker.cancel()
        async with self.lock:
            await asyncio.to_thread(kdc.stop)

    async def _sync(self):
        async with self.lock:
            try:
                await asyncio.to_thread(kdc.sync, self.enabled)
                self.error = ""
            except Exception as e:
                if str(e) != self.error:
                    decky.logger.exception("KDE Connect")
                self.error = str(e)

    async def _keep(self):
        while True:
            await self._sync()
            await asyncio.sleep(10)

    async def set_enabled(self, enabled):
        self.enabled = enabled is True
        os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
        with open(SETTINGS, "w") as f:
            json.dump({"enabled": self.enabled}, f)
        await self._sync()
        return await self.state()

    async def state(self):
        s = {"enabled": self.enabled, "running": False, "devices": [], "error": self.error}
        try:
            s["running"] = await asyncio.to_thread(kdc.running)
            if s["running"]:
                s["devices"] = await asyncio.to_thread(kdc.devices)
        except Exception as e:
            s["error"] = s["error"] or str(e)
        return s

    async def act(self, device, action):
        try:
            await asyncio.to_thread(kdc.act, device, action)
            return ""
        except Exception as e:
            return str(e)

    async def refresh(self):
        try:
            await asyncio.to_thread(kdc.refresh)
            return ""
        except Exception as e:
            return str(e)
