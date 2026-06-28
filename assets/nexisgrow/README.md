# NexisGrow logo

Drop your official logo file here:

```
assets/nexisgrow/logo.png
```

Supported formats: `.png` (recommended), `.jpg`, `.webp`, `.svg`

After adding the file, re-run:

```bash
python run_nexisgrow_daily.py
```

The logo appears on:
- Carousel slides (top-right watermark area)
- Infographic footer (bottom-right)

Config lives in `nexisgrow-brand.json` under `"logo"`.

Optional: set `"logo.url"` to a direct image URL if you prefer not to store a local file.
