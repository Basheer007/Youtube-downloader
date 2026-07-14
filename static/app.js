const form = document.querySelector('#fetch-form');
const statusText = document.querySelector('#status');
const result = document.querySelector('#result');
const title = document.querySelector('#title');
const author = document.querySelector('#author');
const thumbnail = document.querySelector('#thumbnail');
const duration = document.querySelector('#duration');
const download = document.querySelector('#download');

function setStatus(message, isError = false) {
  statusText.textContent = message;
  statusText.classList.toggle('error', isError);
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  result.classList.add('hidden');
  setStatus('Fetching video details...');

  const url = new FormData(form).get('url');

  try {
    const response = await fetch('/api/fetch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.error || 'Unable to fetch this video.');
    }

    title.textContent = payload.title;
    author.textContent = payload.author ? `By ${payload.author}` : '';
    duration.textContent = payload.duration ? `Duration ${payload.duration}` : '';
    thumbnail.src = payload.thumbnail || '';
    thumbnail.hidden = !payload.thumbnail;
    download.href = payload.downloadUrl;
    result.classList.remove('hidden');
    setStatus('Video fetched. Use the button below to download.');
  } catch (error) {
    setStatus(error.message, true);
  }
});
