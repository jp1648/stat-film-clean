# Export and handoff

Use 1080 × 1920 at 30 fps for a vertical review unless the destination calls for a different canvas. H.264, yuv420p, AAC, selectable English captions, named chapters and a fast-start MP4 worked on the iPhone. Keep a separate subtitle file during review. Recheck chapter offsets after any edit that changes duration.

Keep each episode’s source media, voice takes, renders and caches outside version control. Follow the host’s storage policy. Use environment variables or ignored local configuration for file locations. Store credentials in a local credential manager.

When the user authorizes a phone transfer, prefer Taildrop for large media. Verify the recipient is the intended paired device, currently online and in the Taildrop target list. Use a unique filename and send only the reviewed file. If status is uncertain, check before retrying. Log the receipt, filename, size and timestamp. A local deletion leaves phone copies intact.

Retain selected takes and the previous approved cut until the next cut passes review. Before requested cleanup, confirm the exact master by decoding it and comparing its hash before and after. Keep shared data, model caches used elsewhere, and this reusable repo out of episode cleanup. Track any exceptions in the handoff.
