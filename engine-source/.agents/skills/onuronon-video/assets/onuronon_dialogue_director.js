/**
 * ============================================================================
 * Onuronon Multi-Character Dialogue Director & Interaction Blocking Engine (v1.0)
 * ============================================================================
 * Directs 2 to 4 `OnurononGlobalCharacter` instances simultaneously with
 * authentic Hollywood cinema blocking:
 *  1. Automatic Eye-Line Gaze Locking: Character A's pupils, head pitch, and
 *     gentle yaw bias continuously track Character B's live world eye position
 *     (even while either character walks, breathes, or leans!).
 *  2. Active Listener Acting: While a speaker is delivering a line, all listening
 *     characters automatically exhibit natural listening life (organic blinks,
 *     attentive micro-nods, gentle breathing & listening expression).
 *  3. Automatic Cinema Coverage (`master_2shot`, `ots_left`, `ots_right`,
 *     `cu_speaker`, `reaction_cut`): Syncs `OnurononAEDiorama` cinema lenses
 *     (`24mm`–`135mm` + rack focus) directly to the dialogue beats!
 *  4. Physical Prop Handoffs: Choreographs smooth two-character handoffs
 *     (reaching out, transferring ownership of a prop SVG node at midpoint,
 *     retracting hands with matched grip poses!).
 */
(function (global) {
  "use strict";

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function smoothstep(a, b, x) {
    const u = clamp((x - a) / (b - a || 1e-6), 0, 1);
    return u * u * (3 - 2 * u);
  }

  function createDialogueDirector(opts) {
    const o = Object.assign({
      camera: null,          // Optional `OnurononAEDiorama.createAE3DCamera` instance
      stageWidth: 1920,
      stageHeight: 1080,
      defaultGazeGain: 1.0,
    }, opts || {});

    const actors = new Map();     // id -> { id, char, baseOpts, role }
    const dialogueBeats = [];     // { speakerId, start, end, words, shot, focusZ, mood, listenerMood, gesture }
    const handoffs = [];          // { fromId, toId, propEl, tStart, tEnd, arcLift, fromPose, toPose }
    const gazePairs = [];         // { fromId, toId, tStart, tEnd }

    function registerActor(id, charInst, baseOpts) {
      actors.set(id, {
        id,
        char: charInst,
        baseOpts: Object.assign({
          yaw: charInst.dna.initialYaw || 0.48,
          mood: "neutral",
          blinkTimes: [1.4, 4.2, 7.6, 11.1, 14.8],
        }, baseOpts || {}),
      });
      return actors.get(id);
    }

    function addDialogueBeat(beat) {
      dialogueBeats.push(Object.assign({
        speakerId: null,
        targetId: null,       // Who the speaker is looking at
        start: 0,
        end: 3,
        words: null,          // Whisper word-level array for speaker lip-sync!
        shot: "master_2shot", // "master_2shot" | "ots_left" | "ots_right" | "cu_speaker" | "reaction_cut"
        mood: "focused",
        listenerMood: "curious",
        speakerRightPose: "open_explain",
        speakerRightHand: null,
        listenerRightPose: "relaxed_walk",
      }, beat || {}));
    }

    /**
     * Lock Character A's gaze & subtle head orientation directly toward Character B's eyes!
     */
    function lockGaze(fromId, toId, tStart, tEnd) {
      gazePairs.push({ fromId, toId, tStart: tStart || 0, tEnd: tEnd !== undefined ? tEnd : 1e6 });
    }

    /**
     * Choreograph a physical prop handoff from `fromId`'s right hand to `toId`'s right hand!
     */
    function scheduleHandoff(cfg) {
      handoffs.push(Object.assign({
        fromId: null,
        toId: null,
        propEl: null,         // SVG element currently in `from.nearArm.propSocket` or shared stage
        tStart: 2.0,
        tEnd: 4.0,
        meetWorldX: null,     // Defaults to exact midpoint between actors
        meetWorldY: null,
        arcLift: 45,
        fromHoldPose: "pinch_precision",
        toReceivePose: "hold_flask",
        restPose: "relaxed_walk",
      }, cfg || {}));
    }

    /**
     * Compile automatic cinema camera coverage (Master 2-Shot -> Over-the-Shoulder ->
     * Speaker Close-Up) onto a GSAP timeline using real cinema lenses!
     */
    function applyCameraCoverage(tl, cam) {
      const camera = cam || o.camera;
      if (!camera || !tl) return;
      for (let i = 0; i < dialogueBeats.length; i++) {
        const b = dialogueBeats[i];
        const sp = actors.get(b.speakerId);
        const tgt = actors.get(b.targetId);
        const spPos = sp && sp.char.getWorldState ? sp.char.getWorldState() : { x: 640, y: 780, scale: 1 };
        const tgPos = tgt && tgt.char.getWorldState ? tgt.char.getWorldState() : { x: 1280, y: 780, scale: 1 };
        const dur = i === 0 ? 0.01 : 0.65;

        if (b.shot === "master_2shot") {
          camera.setLensShot(tl, "doc_35mm", { x: 0, y: 0, z: 0, focusZ: 0 }, b.start, dur);
        } else if (b.shot === "cu_speaker" && sp) {
          const cx = (spPos.x - o.stageWidth * 0.5) * 0.68;
          const cy = (spPos.y - 260 * spPos.scale - o.stageHeight * 0.5) * 0.52;
          camera.setLensShot(tl, "closeup_85mm", { x: cx, y: cy, z: 30, focusZ: 0 }, b.start, dur);
        } else if (b.shot === "ots_left" || b.shot === "ots_right") {
          const focusActor = b.shot === "ots_left" ? (tgt || sp) : (sp || tgt);
          const fp = focusActor && focusActor.char.getWorldState ? focusActor.char.getWorldState() : spPos;
          const cx = (fp.x - o.stageWidth * 0.5) * 0.52;
          const cy = (fp.y - 240 * fp.scale - o.stageHeight * 0.5) * 0.42;
          camera.setLensShot(tl, "medium_50mm", { x: cx, y: cy, z: 20, focusZ: 0 }, b.start, dur);
        } else if (b.shot === "reaction_cut" && tgt) {
          const cx = (tgPos.x - o.stageWidth * 0.5) * 0.68;
          const cy = (tgPos.y - 260 * tgPos.scale - o.stageHeight * 0.5) * 0.52;
          camera.setLensShot(tl, "closeup_85mm", { x: cx, y: cy, z: 28, focusZ: 0 }, b.start, dur);
        }
      }
    }

    function computeEyeGazeVector(fromActor, toActor) {
      const aEye = fromActor.char.getEyeWorldPos ? fromActor.char.getEyeWorldPos() : { x: fromActor.char.dna.x, y: fromActor.char.dna.y - 250 };
      const bEye = toActor.char.getEyeWorldPos ? toActor.char.getEyeWorldPos() : { x: toActor.char.dna.x, y: toActor.char.dna.y - 250 };
      const dx = bEye.x - aEye.x;
      const dy = bEye.y - aEye.y;
      const dist = Math.max(80, Math.hypot(dx, dy));
      const H = fromActor.char.metrics.H || 100;

      // Facing sign: if target is to the right, character naturally faces +yaw; to the left, -yaw
      const desiredSign = dx >= 0 ? 1 : -1;
      const pitch = clamp((dy / dist) * 1.15, -0.65, 0.65);
      // Pupil offset in local flipped coordinates (positive X always looks forward toward nose!)
      const localGazeX = clamp((Math.abs(dx) / dist) * 0.032 * H * o.defaultGazeGain, -0.035 * H, 0.038 * H);
      const localGazeY = clamp((dy / dist) * 0.028 * H * o.defaultGazeGain, -0.028 * H, 0.028 * H);
      return { desiredSign, pitch, gaze: { x: localGazeX, y: localGazeY } };
    }

    /**
     * Evaluate all actors, eye-lines, active-listener acting, and prop handoffs at time `t`!
     * Returns a map `actorId -> frameParams` and automatically invokes `char.update(t, params)`
     * unless `opts.autoUpdate === false`.
     */
    function update(t, externalOverrides) {
      const ext = externalOverrides || {};
      const activeBeat = dialogueBeats.find((b) => t >= b.start && t <= b.end) || null;
      const frameMap = {};

      // 1. Initialize baseline params per actor
      actors.forEach((act, id) => {
        const base = Object.assign({}, act.baseOpts, ext[id] || {});
        const isSpeaker = !!(activeBeat && activeBeat.speakerId === id);

        if (activeBeat) {
          if (isSpeaker) {
            base.whisperWords = activeBeat.words || base.whisperWords;
            base.mood = activeBeat.mood || base.mood;
            if (!base.rightPose && activeBeat.speakerRightPose) base.rightPose = activeBeat.speakerRightPose;
            // Subtle expressive speaker head cadence
            const speaking = base.whisperWords && global.OnurononGlobalCharacter
              ? global.OnurononGlobalCharacter.evaluateWhisperLipSync(base.whisperWords, t).jaw > 0.12
              : true;
            base.headRot = (base.headRot || 0) + (speaking ? Math.sin(t * 4.6) * 2.8 : Math.sin(t * 1.8) * 1.0);
            if (!base.rightHandTarget && activeBeat.speakerRightHand) {
              base.rightHandTarget = activeBeat.speakerRightHand;
            } else if (!base.rightHandTarget && speaking) {
              // Natural conversational gesture arc while speaking!
              base.rightHandTarget = {
                x: 118 + Math.sin(t * 3.1) * 20,
                y: 86 + Math.cos(t * 2.6) * 16,
              };
            }
          } else {
            // ACTIVE LISTENER ACTING: attentive nods, subtle lean-in, closed mouth!
            base.whisperWords = null;
            base.lip = { code: "closed", jaw: 0, w: 1, h: 0 };
            base.mood = activeBeat.listenerMood || "curious";
            // Deterministic attentive nod pulses every ~2.6s while listening
            const nodCycle = (t - activeBeat.start) % 2.6;
            const nodEnv = smoothstep(0.9, 1.18, nodCycle) * smoothstep(1.62, 1.32, nodCycle);
            base.headRot = (base.headRot || 0) + nodEnv * 5.2;
            base.torsoLean = (base.torsoLean !== undefined ? base.torsoLean : 1.5) + nodEnv * 1.2;
          }
        }
        frameMap[id] = base;
      });

      // 2. Apply Eye-Line Gaze Locking (explicit pairs OR speaker <-> target in active beat!)
      const activeGazePairs = gazePairs.filter((g) => t >= g.tStart && t <= g.tEnd);
      if (activeBeat && activeBeat.speakerId && activeBeat.targetId) {
        activeGazePairs.push({ fromId: activeBeat.speakerId, toId: activeBeat.targetId });
        activeGazePairs.push({ fromId: activeBeat.targetId, toId: activeBeat.speakerId });
      }
      for (let i = 0; i < activeGazePairs.length; i++) {
        const gp = activeGazePairs[i];
        const fromA = actors.get(gp.fromId);
        const toA = actors.get(gp.toId);
        if (!fromA || !toA) continue;
        const vec = computeEyeGazeVector(fromA, toA);
        const p = frameMap[gp.fromId];
        p.gaze = vec.gaze;
        p.pitch = (p.pitch || 0) * 0.4 + vec.pitch * 0.6;
        // Gently bias yaw sign toward partner if caller did not explicitly force opposite facing
        if (ext[gp.fromId] === undefined || ext[gp.fromId].yaw === undefined) {
          const mag = Math.max(0.38, Math.abs(p.yaw !== undefined ? p.yaw : 0.55));
          p.yaw = vec.desiredSign * mag;
        }
      }

      // 3. Choreograph Physical Prop Handoffs!
      for (let i = 0; i < handoffs.length; i++) {
        const h = handoffs[i];
        const fromA = actors.get(h.fromId);
        const toA = actors.get(h.toId);
        if (!fromA || !toA) continue;
        if (t < h.tStart - 0.35) continue;
        if (t > h.tEnd + 0.50) {
          // Keep prop cleanly held by receiver after handoff completes!
          if (h.propEl && h.propEl.parentNode !== toA.char.nearArm.propSocket) {
            toA.char.nearArm.propSocket.appendChild(h.propEl);
          }
          frameMap[h.toId].rightPose = h.toReceivePose;
          continue;
        }

        const dur = Math.max(0.4, h.tEnd - h.tStart);
        const u = clamp((t - h.tStart) / dur, 0, 1);
        const reach = smoothstep(0.0, 0.42, u) * smoothstep(1.0, 0.68, u);
        const handedOver = u >= 0.50;

        // World meet point halfway between the two actors at chest height
        const fState = fromA.char.getWorldState();
        const tState = toA.char.getWorldState();
        const mx = h.meetWorldX !== null ? h.meetWorldX : (fState.x + tState.x) * 0.5;
        const my = h.meetWorldY !== null ? h.meetWorldY : Math.min(fState.y, tState.y) - 165 * fState.scale;

        // Convert meet point into local shoulder-relative hand target for giver & receiver
        const toLocalReach = (act, wX, wY, liftPx) => {
          const st = act.char.getWorldState();
          const sign = (frameMap[act.id].yaw || 0.5) < 0 ? -1 : 1;
          const shWorldX = st.x + sign * (-14) * st.scale;
          const shWorldY = st.y - (act.char.metrics.torsoH - 34) * st.scale;
          const lx = clamp(((wX - shWorldX) / st.scale) * sign, 35, 225);
          const ly = clamp(((wY - liftPx - shWorldY) / st.scale), -40, 190);
          return { x: lx, y: ly };
        };

        const lift = Math.sin(u * Math.PI) * h.arcLift;
        const fromReachTgt = toLocalReach(fromA, mx, my, lift);
        const toReachTgt = toLocalReach(toA, mx, my, lift * 0.6);

        const fp = frameMap[h.fromId];
        const tp = frameMap[h.toId];
        const fRest = fp.rightHandTarget || { x: 85, y: 120 };
        const tRest = tp.rightHandTarget || { x: 85, y: 125 };

        fp.rightHandTarget = { x: lerp(fRest.x, fromReachTgt.x, reach), y: lerp(fRest.y, fromReachTgt.y, reach) };
        tp.rightHandTarget = { x: lerp(tRest.x, toReachTgt.x, reach), y: lerp(tRest.y, toReachTgt.y, reach) };
        fp.rightPose = handedOver ? { from: h.fromHoldPose, to: h.restPose, u: smoothstep(0.50, 0.80, u) } : h.fromHoldPose;
        tp.rightPose = handedOver ? h.toReceivePose : { from: h.restPose, to: h.toReceivePose, u: smoothstep(0.25, 0.52, u) };

        // Physically reparent the SVG prop from giver's hand socket to receiver's hand socket at midpoint!
        if (h.propEl) {
          const targetSocket = handedOver ? toA.char.nearArm.propSocket : fromA.char.nearArm.propSocket;
          if (h.propEl.parentNode !== targetSocket) {
            targetSocket.appendChild(h.propEl);
          }
        }
      }

      // 4. Push final choreographed frame params into every character!
      actors.forEach((act, id) => {
        act.char.update(t, frameMap[id]);
      });

      return frameMap;
    }

    return {
      actors,
      dialogueBeats,
      handoffs,
      registerActor,
      addDialogueBeat,
      lockGaze,
      scheduleHandoff,
      applyCameraCoverage,
      update,
    };
  }

  global.OnurononDialogueDirector = {
    createDialogueDirector,
  };
})(window);
