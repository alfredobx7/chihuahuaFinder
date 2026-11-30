const STOP_QUESTION = "Stop the run now?\n\nIt ends within a few seconds and no new model is saved. chihuahua.pt keeps the model it had, and the public page is not changed.";

function showLive() {
  $("status").hidden = !data.status;
  $("status").textContent = data.status;
  const share = data.progress;
  $("live").hidden = share == null;
  if (share == null) return;
  const shown = Math.floor(100 * share);
  $("bar").value = shown;
  $("percent").textContent = shown + "% done";
  const stop = $("stopButton");
  stop.disabled = data.stopping;
  stop.textContent = data.stopping ? "Stopping …" : "Stop";
  stop.onclick = async () => {
    if (!confirm(STOP_QUESTION)) return;
    stop.disabled = true;
    const r = await post("/stop");
    $("publishNote").textContent = r.error || r.message;
  };
}

function hideLive(reason) {
  $("status").hidden = false;
  $("status").textContent = reason;
  $("live").hidden = true;
}
