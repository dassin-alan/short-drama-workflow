# Manifest

Provide a JSON object with export, versions and shots. The versions object maps asset IDs to revisions. Each shot has a unique string id, integer start and positive frames, state approved, assets mapping, and in and out continuity labels. Optional cut_reason explains an intentional change. Start at frame zero and keep cuts contiguous.

~~~json
{"export":{"width":180,"height":320,"fps":24,"audio":"aac","codec":"mpeg4","container":"mp4"},"versions":{"set":"v1"},"shots":[{"id":"A","start":0,"frames":48,"assets":{"set":"v1"},"state":"approved","in":"open","out":"closed"}]}
~~~

Use null audio to waive the codec requirement. Use constant frame rate, one video track, and the FFprobe codec names. Duration tolerance is one frame. Full mode also compares the decoded frame count exactly. This checks declared labels and track decoding, without matching individual pixels, dialogue or soundtrack content to a storyboard. Use local, self-contained files only. External tools have a 120-second timeout per operation.

Return codes are 0 for success in the requested mode, 1 for review, 2 for a conflict or 3 for incomplete verification. A missing decoder cannot grant full coverage.
