// Adds a front-end-only `family` dropdown to Gemma4 Describe that filters the
// `preset` dropdown to one presets.json group (plus "custom").
//
// The widget has serialize=false, so it never enters widgets_values: saved
// workflows keep their positional layout, and the backend never sees it. The
// selection is kept in node.properties.gemma4_family instead.
import { app } from "../../scripts/app.js";

const SEP = " / ";
const ALL = "All";
const PROP = "gemma4_family";

function fullPresetList(node, fallback) {
  const def = node.constructor?.nodeData?.input?.required?.preset?.[0];
  return Array.isArray(def) && def.length ? def : fallback;
}

function groupsOf(values) {
  const groups = [];
  for (const v of values) {
    const i = v.indexOf(SEP);
    if (i > 0) {
      const g = v.slice(0, i);
      if (!groups.includes(g)) groups.push(g);
    }
  }
  return groups;
}

app.registerExtension({
  name: "gemma4.describe.family",

  nodeCreated(node) {
    if (node.comfyClass !== "Gemma4Describe") return;
    const presetW = node.widgets?.find((w) => w.name === "preset");
    if (!presetW || !Array.isArray(presetW.options?.values)) return;
    const initial = [...presetW.options.values];

    const apply = (family, fromUser) => {
      const all = fullPresetList(node, initial);
      const groups = groupsOf(all);
      familyW.options.values = [ALL, ...groups];
      if (!familyW.options.values.includes(family)) family = ALL;
      familyW.value = family;
      const filtered =
        family === ALL
          ? all
          : all.filter((v) => v.startsWith(family + SEP) || !v.includes(SEP));
      presetW.options.values = filtered;
      // Only move the selection when the user changes family; on load a saved
      // (possibly legacy) preset value must be left exactly as it was.
      if (fromUser && !filtered.includes(presetW.value)) {
        presetW.value = filtered.find((v) => v.startsWith(family + SEP)) ?? filtered[0];
        presetW.callback?.(presetW.value);
      }
      node.setDirtyCanvas?.(true, true);
    };

    const familyW = node.addWidget(
      "combo",
      "family",
      ALL,
      (v) => {
        node.properties ??= {};
        node.properties[PROP] = v;
        apply(v, true);
      },
      { values: [ALL, ...groupsOf(initial)], serialize: false },
    );
    familyW.serialize = false;
    familyW.tooltip = "Filter the preset list to one model family (front-end only).";

    // Show it directly above `preset`.
    const widgets = node.widgets;
    widgets.splice(widgets.indexOf(familyW), 1);
    widgets.splice(widgets.indexOf(presetW), 0, familyW);

    const onConfigure = node.onConfigure;
    node.onConfigure = function (info) {
      const r = onConfigure?.apply(this, arguments);
      apply(this.properties?.[PROP] ?? ALL, false);
      return r;
    };
    apply(node.properties?.[PROP] ?? ALL, false);
  },
});
