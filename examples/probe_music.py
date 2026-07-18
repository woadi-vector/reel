import replicate

# Resolve model + version, then run the version object directly.
m = replicate.models.get("meta/musicgen")
v = m.versions.list()[0]
print("version:", v.id)

print("running via version object...")
out = replicate.run(
    v,
    input={
        "prompt": "tense cinematic horror underscore, low strings, sub bass drone",
        "duration": 8,
        "model_version": "stereo-melody-large",
    },
)
print("OUTPUT:", out)