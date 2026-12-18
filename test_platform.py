import os
from pathlib import Path, PurePosixPath
import plistlib
import tempfile
import unittest
from unittest.mock import patch

import deploy
import desktop


class Platform(unittest.TestCase):
    def test_plist(self):
        args=["/Applications/LLM Wiki.app/test","--project","/Users/example/团队 知识库"]
        job=plistlib.loads(desktop.launch_agent("org.agentwiki.mcp",args,True))
        self.assertEqual(job["ProgramArguments"],args)
        self.assertTrue(job["RunAtLoad"] and job["KeepAlive"])

    def test_unit(self):
        s=deploy.unit(PurePosixPath("/opt/Agent Wiki"),"/srv/团队 知识库","/home/a/state",
                      "https://wiki.example.org",True,"")
        self.assertIn('"/srv/团队 知识库"',s)
        self.assertIn('"--watch"',s)
        self.assertIn('UMask=0077',s)
        with self.assertRaises(ValueError):
            deploy.quote("bad\nname")

    def test_skeleton(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"测试"
            desktop.init_project(root)
            self.assertTrue((root/"schema.md").is_file())
            self.assertTrue((root/"raw/sources").is_dir())
            self.assertTrue((root/"wiki/media").is_dir())
            with self.assertRaises(FileExistsError):
                desktop.init_project(root)

    def test_reject_corrupt_packages(self):
        with tempfile.TemporaryDirectory() as d:
            for system,(name,_) in deploy.ASSETS.items():
                (Path(d)/name).write_bytes(b"bad")
                with self.assertRaises(SystemExit):
                    deploy.asset(Path(d),system)

    def test_target_detection(self):
        from platform_install import detect
        for args,key in [(("Windows","AMD64"),"windows-x64"),(("Darwin","arm64"),"macos-arm64"),
            (("Linux","x86_64","ubuntu debian"),"linux-deb-x64"),(("Linux","arm64","debian"),"linux-deb-arm64"),
            (("Linux","x86_64","rhel fedora"),"linux-rpm-x64"),(("Linux","aarch64","rocky"),"linux-rpm-arm64")]:
            self.assertEqual(detect(*args),key)
        for args in [("Windows","ARM64"),("Darwin","x86_64"),("Linux","x86_64","alpine")]:
            with self.assertRaises(SystemExit):
                detect(*args)
