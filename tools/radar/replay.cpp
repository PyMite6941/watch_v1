// Replays a recording from radar_log.py through the watch's own gesture code, so you can
// try other settings on your PC before changing the watch.
//
//   g++ -std=c++17 -I../../firmware/watch_v1 replay.cpp -o replay
//   ./replay taps.csv                       # the watch's settings
//   ./replay taps.csv swipeMm=25 tapMs=400  # try others
//
// Settings you can change (see RadarTuning in firmware/watch_v1/radar_gesture.h):
//   nearMm farMm swipeMm swipeMs stillMm tapMs holdMs downFrames upFrames
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include "radar_gesture.h"

int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "usage: %s recording.csv [name=value ...]\n", argv[0]); return 1; }
  RadarGestures g;
  for (int i = 2; i < argc; i++) {
    const char *eq = strchr(argv[i], '=');
    if (!eq) continue;
    long v = atol(eq + 1);
    std::string name(argv[i], eq - argv[i]);
#define SET(f) if (name == #f) g.tune.f = v;
    SET(nearMm) SET(farMm) SET(swipeMm) SET(swipeMs) SET(stillMm) SET(tapMs) SET(holdMs) SET(downFrames) SET(upFrames)
  }
  FILE *f = fopen(argv[1], "r");
  if (!f) { perror(argv[1]); return 1; }
  char line[128];
  fgets(line, sizeof(line), f);                       // header
  int counts[5] = {}, watchCount = 0;
  unsigned long first = 0;
  while (fgets(line, sizeof(line), f)) {
    unsigned long ms; unsigned mm; char rest[64] = "";
    if (sscanf(line, "%lu,%u,%*[^,],%63s", &ms, &mm, rest) < 2) continue;
    if (!first) first = ms;
    if (rest[0]) watchCount++;
    RadarGesture r = g.feed({ (uint32_t)ms, mm > 0, (uint16_t)mm });
    if (r != RG_NONE) {
      counts[r]++;
      printf("%7.2f s  %-4s  (the watch said: %s)\n", (ms - first) / 1000.0, radarGestureName(r), rest[0] ? rest : "nothing");
    }
  }
  printf("\ntaps %d, swipe in %d, swipe out %d, holds %d  (the watch found %d gestures)\n",
         counts[RG_TAP], counts[RG_SWIPE_IN], counts[RG_SWIPE_OUT], counts[RG_HOLD], watchCount);
}
