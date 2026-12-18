(async () => {
  const videoId = location.pathname.split("/").filter(Boolean).pop();
  const jsonHeaders = { "content-type": "application/json" };

  const formatTimestamp = (seconds) => {
    const minutes = String(Math.floor(seconds / 60)).padStart(2, "0");
    const rest = String(Math.floor(seconds % 60)).padStart(2, "0");
    return `${minutes}:${rest}`;
  };

  const fetchJson = async (url, options) => {
    const response = await fetch(url, options);
    if (!response.ok) throw new Error(`${url.split("?")[0]} returned ${response.status}`);
    return response.json();
  };

  const fetchVideoUrl = async () => {
    try {
      const body = await fetchJson(`/api/campaigns/sessions/${videoId}/transcoded-url`, {
        method: "POST",
        headers: jsonHeaders,
        body: JSON.stringify({ anonID: crypto.randomUUID(), deviceID: null, force_original: false, password: null }),
      });
      if (typeof body?.url !== "string" || !body.url.startsWith("https://")) return { error: "no video url in response" };
      return { url: body.url };
    } catch (error) {
      return { error: String(error.message ?? error) };
    }
  };

  const fetchTranscript = async () => {
    try {
      const body = await fetchJson("/graphql", {
        method: "POST",
        headers: { ...jsonHeaders, "x-loom-request-source": "loom_web" },
        body: JSON.stringify({
          operationName: "FetchVideoTranscript",
          variables: { videoId, password: null },
          query:
            "query FetchVideoTranscript($videoId: ID!, $password: String) { fetchVideoTranscript(videoId: $videoId, password: $password) { ... on VideoTranscriptDetails { source_url } } }",
        }),
      });
      const sourceUrl = body?.data?.fetchVideoTranscript?.source_url;
      if (!sourceUrl) return { error: "no transcript" };
      const transcript = await fetchJson(sourceUrl);
      if (!Array.isArray(transcript?.phrases)) return { error: "transcript has no phrases" };
      return { text: transcript.phrases.map((phrase) => `${formatTimestamp(phrase.ts)} ${phrase.value}`).join("\n") };
    } catch (error) {
      return { error: String(error.message ?? error) };
    }
  };

  const saveAsDownload = (result) => {
    const fileName = `watch-loom-${videoId}.json`;
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(result)], { type: "application/json" }));
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    link.remove();
    return fileName;
  };

  const [video, transcript] = await Promise.all([fetchVideoUrl(), fetchTranscript()]);
  const result = { videoId, title: document.title.replace(/ \| Loom$/, ""), video, transcript };
  const status = { video: video.error ?? "ok", transcript: transcript.error ?? "ok" };
  if (globalThis.WATCH_LOOM_DOWNLOAD) return { ...status, downloaded: saveAsDownload(result) };
  return result;
})()
