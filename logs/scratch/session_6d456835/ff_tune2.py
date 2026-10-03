exec(open("/private/tmp/claude-501/-Users-kanchetidevieswar-neosss/6d456835-637a-4040-bd80-5c970730efd5/scratchpad/ff_tune.py").read().split("for cfg in")[0])
for cfg in [(0.1, 2.0, 100, True), (0.03, 1.0, 100, True), (0.03, 4.0, 100, True), (0.03, 2.0, 50, True)]:
    run(*cfg, epochs=3)
