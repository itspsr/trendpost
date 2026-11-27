# Extending TrendPost

## Collector

Implement the structural `Collector` protocol in `src/trendpost/collectors/base.py`. A collector receives one Context with settings, a cached HTTP reader and the UTC run clock. Yield an Item per valid result. Preserve the source's publication timestamp and skip missing dates. Use a stable source name across all queries on the same service. Popularity is a nonnegative count. Keep collection bounded and document what the number measures.

Register the instance in `collectors/run.py`. The dispatcher filters the final window and isolates a failing source. Add fixtures for stale, future, malformed and valid items. A network fixture must feed bytes through the parser. Add settings and README entries for new options.

## LLM adapter

Implement `complete(prompt: str, model: str) -> str` in `llm/providers.py`. Return the raw textual JSON response. Use `http.key` for credentials and `http.post` for sanitized HTTP errors. Map the adapter in `provider()`, add the writer option and model default to Settings, the example YAML and UI selector. Add the environment variable to .env.example and the configuration table. The shared writer owns evidence validation, the retry, weighted length and hashtags. Test malformed JSON followed by a successful correction.

## Image adapter

Implement `render(prompt, model) -> bytes` and register the backend in imaging/render.py and Settings. Return an encoded raster. The renderer owns final encoding, label placement, alt text and fallback.
