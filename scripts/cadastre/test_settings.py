from scripts.cadastre.load_gold import load_configuration, get_settings

config = load_configuration()
settings = get_settings(config)

print("Definition version :", settings["definition_version"])
print("Loading strategy   :", settings["loading_strategy"])

assert settings["definition_version"] == "cadastre-gold-v4"
assert settings["loading_strategy"] == "full_snapshot"

print("VERIFICATION OK")