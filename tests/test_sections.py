import unittest, sys
from pathlib import Path
from unittest.mock import patch
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import generate_episode_scripts as g
from build_episode_batch import make_batch

class DeepTests(unittest.TestCase):
    def setUp(self):
        self.slot=next(s for s in make_batch(date(2026,12,28))["slots"] if s['type']=='deep')
        self.sources=[dict(title="Fuente",url=f"https://example.org/{i}") for i in range(4)]

    @patch.object(g, "call_gemma")
    def test_retries_only_bad_section(self, model):
        def part(i):
            script="\n".join(("Marina" if j%2==0 else "Diego")+": "+" ".join(
                f"texto{i}a{j}b{k}" for k in range(60)) for j in range(12))
            return dict(script=script, title="Título", description="Tema", editorial_status="ready", story_ids=[f"S{i%4+1}"])
        model.side_effect=[part(0),dict(part(1),script="Diego: corto")]+[part(i) for i in range(1,6)]
        draft=g.draft_deep(self.slot,self.sources,"local")
        self.assertEqual(model.call_count,7)
        self.assertEqual(g.validate_script(self.slot,draft,self.sources),[])
        self.assertEqual(len(draft["story_ids"]),4)

    @patch.object(g, "call_gemma")
    def test_respects_hold(self, model):
        model.return_value={"editorial_status":"hold"}
        self.assertEqual(g.draft_deep(self.slot,self.sources,"local"),model.return_value)
        self.assertEqual(model.call_count,1)
