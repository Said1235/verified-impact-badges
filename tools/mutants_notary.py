MUTANTS = [
    ("validator ignores the leader's verdict", 'return mine is not None and mine == leader["verdict"]', 'return mine is not None'),
    ("validator agrees with a leader that errored", 'if not isinstance(leaders, gl.vm.Return):     # leader errored: never agree\n                return False', 'if False:\n                return False'),
    ("unsandboxed nondet API", 'gl.vm.run_nondet_default(', 'gl.vm.run_nondet('),
    ("verdict stored without re-validation", 'if verdict not in VERDICTS:\n            _fail("EVALUATION_UNUSABLE")', 'if False:\n            _fail("EVALUATION_UNUSABLE")'),
    ("claim can be evaluated twice", 'if claim.state != "OPEN":\n            _fail("ALREADY_EVALUATED")', 'if False:\n            _fail("ALREADY_EVALUATED")'),
    ("text bound removed", 'MAX_TEXT_BYTES = 2000', 'MAX_TEXT_BYTES = 10_000_000'),
    ("duplicate ids overwrite", 'if claim_id in self.claims:\n            _fail("CLAIM_EXISTS")', 'if False:\n            _fail("CLAIM_EXISTS")'),
    ("model reply not bounded", 'if len(reply) > MAX_LLM_REPLY_BYTES:\n        return None', 'if False:\n        return None'),
    ("extra keys in the model reply accepted", 'set(data.keys()) != {"verdict"}:\n        return None', 'False:\n        return None'),
    ("comment glued under the runner header", '" }\n\n# Comments are allowed', '" }\n# Comments are allowed'),
    ("hostile text not JSON-escaped in the prompt", 'json.dumps(text, ensure_ascii=False)', 'text'),
]
