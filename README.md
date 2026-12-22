# Event Reel

A Home Assistant integration that describes camera events with AI and keeps them for the
[Event Reel card](https://github.com/oddhus/event-reel-card).

When a camera sees something, Event Reel takes a few frames, asks your AI what is
happening, and stores a short title and description with a key frame. The card shows
them on its timeline together with the clip. Automations can read them too, for daily
summaries or notifications.

- **Any AI.** Event Reel uses Home Assistant's [AI Task](https://www.home-assistant.io/integrations/ai_task/),
  so it works with the AI you already set up: Ollama, OpenAI, Google Gemini, Anthropic
  and others. For camera frames, pick a model that can see images.
- **Nest doorbells and cameras.** Described from their own event clips, which their
  snapshots can't do.
- **Any other camera.** Described from snapshots when a trigger turns on, such as a
  person sensor from Frigate, Reolink or UniFi.
- **Your own sources.** Services let any automation describe a video or an image, or add
  an event it wrote itself.

The card works without this integration. Install it when you want AI descriptions.

## Requirements

- Home Assistant 2026.9 or newer.
- An AI Task entity. With Ollama: add the Ollama integration, add an **AI Task** to it,
  and choose a vision model without a thinking mode, such as `qwen3-vl:4b-instruct` or
  `gemma3:4b`. Thinking variants (plain `qwen3-vl:4b`) can return empty structured answers.

## Installation

1. Make sure [HACS](https://hacs.xyz) is installed.
2. In HACS, search for **Event Reel** and open the integration (Event Reel Card is the
   dashboard card). Or click the button below. It opens HACS on your own Home Assistant
   with this repository selected:

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=oddhus&repository=event-reel&category=integration)

   If the search doesn't find it, add it by hand: in HACS, open the menu (⋮) →
   **Custom repositories**, enter `https://github.com/oddhus/event-reel`, choose the type
   **Integration** and click **Add**. Then search for **Event Reel** again.
3. Click **Download**, then restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → Event Reel**.

## Setup

**Options** (Settings → Devices & services → Event Reel → Configure):

| Option | Default | |
|---|---|---|
| AI Task | the preferred one | Which AI Task entity to use. |
| Language | HA's language | The language of titles and descriptions: a code (`en`, `nb`, `de`) or a name. |
| Keep events for | 30 days | Older events and their key frames are deleted. |
| Extra instructions | | Added to every request, for example what is normal at your home. |
| Retry failed AI requests | on | Try again once after a transient error. The extra request may cost more and delays other jobs. |
| Keep events where the AI sees nothing | off | Off: a false alarm leaves no event. A doorbell ring is always kept. |

**Cameras** (Event Reel → **Add camera**):

| Field | Default | |
|---|---|---|
| Camera | | The camera entity. Events are tagged with it, so the card can show its clip. |
| Name | the camera's name | The name the AI is told. |
| Triggers | | Binary sensors or event entities that start a description. A doorbell's event entity (device class `doorbell`, as from Ring or UniFi Protect) is a ring. Not needed for Nest cameras. |
| Nest events | person, doorbell ring | For Nest cameras: which events to describe. |
| Frames | 3 | How many frames the AI sees. |
| AI Task | Event Reel default | Use a different image-capable AI Task for this camera. |
| Let AI choose the key frame | off | For multiple frames, ask the model which one shows the subject most clearly. |
| First snapshot delay | 0 s | Wait 0–30 seconds before the first snapshot. |
| Pause between snapshots | 1 s | Wait 0.1–30 seconds between snapshots. Nest clip sampling stays the same. |
| Cooldown without activity | automatic | Set a shorter cooldown when the AI sees nothing, including when the event is kept. |
| Cooldown on failure | normal cooldown | Set a shorter cooldown when capture or analysis fails. |
| Cooldown | 90 s | New triggers from the camera are ignored this long after one starts. When the AI finds nothing and no event is kept, it ends at most 10 s after that look. |
| Backup camera | | Another camera that sees the same place, described when this camera's frames can't be had (below). |
| Extra instructions | | Added for this camera only. |

The two optional cooldowns count from the original trigger and take effect once the outcome
is known. Zero allows another trigger immediately after that outcome. Neither setting extends
the normal cooldown. A doorbell ring keeps the normal cooldown. Leave both fields empty to
retain automatic handling, including the 10-second limit after a discarded event.

The camera's AI Task and key frame choice also apply to `event_reel.describe` when the
camera matches a configured camera. An empty camera override uses the integration's AI
Task, which can itself use Home Assistant's preferred task. If an override fails, frames
stay with that task. They are never forwarded to a different model as a fallback.

Frame selection adds one field to the existing AI request. It makes no extra AI call.
Single images keep the original request format. If a choice is missing or out of range,
Event Reel saves the middle frame as usual.

How the frames are taken:

- **Nest cameras** use frames spread over the clip of each Nest event, from the middle of
  equal parts of it: its first and last moments are often empty. Cameras that don't record
  clips send the event's picture instead.
- **Other cameras** take snapshots as soon as a trigger turns on and one second apart by default,
  even while the AI is still busy with another camera.
- **A backup camera**, when set, takes snapshots at the same moment. They are described
  only when the camera's own frames can't be had: Nest sometimes sends a ring whose clip it
  never stores, and a camera can be offline. The AI is then told the backup camera's name,
  and the event keeps the camera and its key frame comes from the backup. A camera such as
  a Frigate camera over the front door makes a good backup for a Nest doorbell. The first
  snapshot delay and the pause between snapshots count for it too, and so do this camera's
  extra instructions. When the AI sees nothing in the backup's snapshots, that is a false
  alarm like any other: the event isn't kept, unless it is a doorbell ring or you keep such
  events. Whoever may see the camera's events also sees the backup's picture in them.
  `event_reel.describe` doesn't use the backup.

The AI is told what the trigger looks for, and the event is labelled with it: `person`,
`vehicle`, `animal`, `package`, `sound` or `motion`. A sensor with the sound device class
hears a sound. For others, it is read from the last word of the entity id or name, in
English or (a few words) Norwegian, ignoring trailing words such as `occupancy`,
`detected`, `alarm` or a number: `person` or `human`, a vehicle (`car`, `truck`,
`vehicle`…), an animal (`dog`, `pet`, `deer`…), a `package`, a sound (`sound`,
`car alarm`, `baby cry`…; not for a sensor that sees or smells, by its device class:
motion, moving, occupancy, presence, smoke, gas or safety) or `motion` (`person_motion` is
a person, but `person_all` is not). Any other last word names nothing, nor do Frigate's
`teddy_bear` and `hot_dog`. So Frigate's
`binary_sensor.drive_car_occupancy` looks for a vehicle, and
`binary_sensor.bus_stop_motion` for motion. The entity id goes first; the name counts
only when the id names nothing. When neither does, a person word (`person`, `people`,
`human`…) anywhere in them means a person. Otherwise an occupancy or presence sensor looks
for a person, and anything else for motion: Frigate's sensors for objects not in that
list, such as `umbrella`, are taken for person sensors. When the AI doesn't name what it
saw, the event's category is what the trigger looked for, or `motion` for a sound.

A doorbell ring is always kept, even when the AI sees nobody, and its category is
`doorbell`. A ring during the cooldown marks the camera's event as a ring; if that look
made no event, the ring gets its own.

The AI describes one event at a time, so a local model is never asked twice at once. When
retries are enabled and a transient error occurs, the AI is asked once more
with the same frames 10 s later; other cameras wait meanwhile. A request the AI Task
rejects, an error that took over a minute, an answer that takes more than 3 minutes and an
unexpected error (a bug in the AI integration) aren't asked again, nor is anything while
the repair below is up. When the AI gives no answer, the event is kept without text.

Nest cameras that stream with WebRTC (most newer models) have no snapshots in Home
Assistant, so triggers on them would only send a placeholder picture. Use their Nest
events instead, and don't pick one as a backup camera.

## When the AI misses something

Turn on debug logging to see why: Settings → Devices & services → Event Reel, open the
menu (⋮) → **Enable debug logging**. The log then shows how long each clip was, which
moments of it the AI saw, and every answer the AI gave.

What can help:

- The camera's **Extra instructions**: tell the AI what is normal there, for example
  "People at the door stand close to the camera and are often only partly in view."
- **Keep events where the AI sees nothing**, so a missed visitor still leaves an event.
- A larger vision model, if your hardware runs one.

## When the AI doesn't answer

When the AI Task answers with an error (also after it was asked again), or doesn't answer
within three minutes, the event gets no description and `analysis: failed`. After three
such events in a row for the same AI Task, a repair under Settings → Repairs says so, with the AI Task (or that
it's the preferred one) and the last error. An event that got no frames, say from a camera
that is offline, isn't asked about and doesn't count either way. The repair goes away when
that task answers again, and when Event Reel is reloaded or removed or Home Assistant
restarts; after that, it takes three new failures to raise it again. The AI Task list in
Event Reel's options shows only the AI Tasks that accept pictures. The text of the error
comes from the AI integration; Event Reel removes what looks like a password, key or token
from it, but can't know every secret.

## Analysis statistics

The diagnostics download includes `analyzer.tasks_since_setup`, grouped by AI Task.
It counts completed AI jobs, retries, failures and discarded empty results. It also
reports consecutive failures, the last successful response in UTC and mean processing
time in seconds, including retry waits and excluding capture and queue time. Jobs with no
frames never reach the AI and are excluded. Statistics reset on reload or restart.
The preferred task appears under `preferred`.

## Reporting a problem

Attach the diagnostics to the issue: Settings → Devices & services → Event Reel, open the
menu (⋮) → **Download diagnostics**. They show the settings, the AI Task you picked and
whether it takes pictures (only "preferred" when you picked none), and, while Event Reel
runs, each camera's triggers and their states, how many analyses wait, which cameras are
cooling down, how many AI answers failed in a row, which media directory is used, and counts of the stored events with when,
where and how the ten newest were made. They leave out your extra instructions and what
the cameras saw: no titles, descriptions or key frames, and a category or label of your
own (from `add_event` or `describe`) shows as "(other)" unless it is one of Event Reel's
own, such as `person`. They do show your entity ids and camera names.

## Services

### `event_reel.describe`

Describe a camera now, from its snapshots, a video or an image. Use it from any
automation to connect a source that isn't covered above.

```yaml
action: event_reel.describe
data:
  camera: camera.front_door
  video: "{{ trigger.event.data.attachment.video }}"  # optional: a Home Assistant path or media source id
  frames: 3
  labels: [person]
response_variable: described   # {"event": {...}} or {"event": null} when nothing was seen
```

A `chime` label makes the category `doorbell`. Otherwise, when the AI doesn't name what it
saw, the category is the first of `person`, `vehicle`, `animal` and `package` in `labels`,
or `motion`.

### `event_reel.add_event`

Add an event you wrote yourself, for example from another AI pipeline.

```yaml
action: event_reel.add_event
data:
  title: Parcel left on the step
  description: A courier in a yellow jacket leaves a box and walks away.
  camera: camera.front_door
  category: package
  image: media-source://media_source/local/snapshots/front_door.jpg
```

### `event_reel.get_events`

Read events, newest first. A daily summary:

```yaml
actions:
  - action: event_reel.get_events
    data:
      start: "{{ now() - timedelta(hours=24) }}"
      categories: [person, doorbell]
      limit: 20
    response_variable: reel
  - action: notify.mobile_app_phone
    data:
      title: "{{ reel.events | count }} camera events today"
      message: >-
        {% for e in reel.events[:5] %}{{ as_timestamp(e.start) | timestamp_custom('%H:%M') }} {{ e.title }}
        {% endfor %}
```

### `event_reel.remove_event`

Remove an event by id, with the key frame Event Reel saved for it. Images you gave to
`add_event` are never deleted. Only administrators and automations may remove events.

## Frigate review summaries

Frigate 0.17 and newer can describe its own reviews with AI (`review.genai` in the Frigate
config), and the Event Reel card shows those on the Frigate rows by itself. To have them
in `event_reel.get_events` and `event_reel_event` too, for a daily summary or a
notification, copy them in with an automation:

```yaml
alias: Frigate review summaries to Event Reel
triggers:
  - trigger: mqtt
    topic: frigate/reviews
    value_template: "{{ value_json.type }}"
    payload: genai             # sent once the summary is ready
variables:
  review: "{{ trigger.payload_json.after }}"
  meta: "{{ review.data.metadata }}"
  objects: "{{ review.data.objects | map('replace', '-verified', '') | list }}"
  camera: >-
    {{ integration_entities('frigate') | select('match', 'camera\.')
       | select('is_state_attr', 'camera_name', review.camera) | first | default('') }}
conditions:
  - "{{ camera != '' and meta.title is defined }}"
actions:
  - action: event_reel.add_event
    data:
      title: "{{ meta.title }}"
      description: "{{ meta.shortSummary or meta.scene }}"
      camera: "{{ camera }}"
      start: "{{ review.start_time | timestamp_local }}"
      end: "{{ (review.end_time or review.start_time) | timestamp_local }}"
      category: >-
        {%- if 'person' in objects -%}person
        {%- elif objects | select('in', ['car', 'motorcycle', 'bicycle', 'truck', 'bus', 'boat']) | list | count -%}vehicle
        {%- elif objects | select('in', ['dog', 'cat', 'bird', 'horse']) | list | count -%}animal
        {%- else -%}motion{%- endif -%}
      labels: "{{ objects }}"
      image: "/api/frigate/frigate/notifications/{{ review.data.detections | first }}/thumbnail.jpg"
mode: queued
```

Replace `frigate/reviews` and the `frigate` in the image path if your Frigate uses another
MQTT topic prefix or instance name. On the card, these events join their Frigate review as
one row.

## Events

Every added, updated or removed event fires `event_reel_event` with
`{"action": "added" | "updated" | "removed", "event": {...}}`. Use it to send a
notification with the AI's description:

```yaml
triggers:
  - trigger: event
    event_type: event_reel_event
    event_data:
      action: added
actions:
  - action: notify.mobile_app_phone
    data:
      title: "{{ trigger.event.data.event.title }}"
      message: "{{ trigger.event.data.event.description }}"
```

## The event format

```json
{
  "id": "4f0c…",
  "start": "2026-10-08T13:44:55+02:00",
  "end": null,
  "camera": "camera.front_door",
  "title": "Child looks out of the door",
  "description": "A child in a grey sweater opens the door and looks outside.",
  "category": "doorbell",
  "labels": ["person", "chime"],
  "key_frame": "media-source://media_source/local/event_reel/2026-10-08/4f0c….jpg",
  "source": "nest",
  "nest": {"device_id": "…", "event_token": "…", "video": true},
  "analysis": "ok"
}
```

- `category`: `person`, `vehicle`, `animal`, `package`, `doorbell` or `motion`, or what
  `add_event` was given.
- `labels`: what started the event. For Nest: `person`, `chime`, `motion` or `sound`. For
  a trigger: `person`, `vehicle`, `animal`, `package`, `sound` or `motion`, or `chime` for a
  doorbell's event entity. A ring during a look, or during the cooldown after it, adds
  `chime`. For the services, what they were given.
- `source`: `nest`, `trigger` or `service`. `trigger` is set to the trigger entity for
  trigger events.
- `analysis`: `ok`, `failed` (the AI didn't answer; the event is kept without text) or
  `none` (added with `add_event`).
- `title` is empty when the event has no AI text, and for a doorbell ring where the AI saw
  nobody in the clip: the ring is the event, so show something like "The doorbell rang".
  The description then says what the clip showed.
- `key_frame`: a media source id. Key frames are stored in your media folder under
  `event_reel/`. For `add_event`, whatever `image` was given.
- `key_frame_number` (one-based) and `frame_count` appear only when a valid AI choice
  was saved. Older events and fallback frames omit both fields.
- `nest`: for Nest events. `video` is `false` for cameras that send only a picture.

The card reads events through the websocket commands `event_reel/events/list`
(`start_time`, `end_time`, `cameras`, `limit` up to 5000) and
`event_reel/events/subscribe`. Both, and `get_events` called by a person, leave out events
of cameras that person isn't allowed to see.

## Coming from LLM Vision

- Add each camera that an LLM Vision automation analysed, with the same trigger entity.
  Add Nest doorbells without triggers.
- Replace `llmvision.get_events` with `event_reel.get_events`. The events have the same
  `start`, `title`, `description` and `key_frame` fields; `key_frame` is a media source id.
- For Frigate cameras, Frigate can write its own review summaries with GenAI
  (`review.genai` in Frigate 0.17+). The card shows those without this integration; copy
  them in (see [Frigate review summaries](#frigate-review-summaries)) when your
  automations should see them.

## Privacy

Frames are sent only to the AI Task you choose. With a local model such as Ollama they
stay in your network. Key frames are kept in your media folder until the retention ends.
Removing the integration deletes all its events and key frames.

## License

MIT
