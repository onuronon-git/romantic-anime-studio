# Public functions of every engine

Read from the files by `engine2d/tools/capabilities.py`. Do not edit by hand. Quicker: `studio.py api ENGINE [WORD]`. For `engine2d` see `engine2d/docs/CAPABILITIES.md`.

## onuronon_ae_diorama.js
Archive photos in depth (`photos`). `createAE3DCamera`, `cinemaCut`, `oneTakeTransition`, `createEraPhysicsCanvas`, `attachLivingCharacterMotion`

## onuronon_cinema2d.js
Camera stage, nature, SVG places (`stage`). `ANATOMY_LIMITS`, `LENS_PRESETS`, `SHOT_PRESETS`, `resolveCameraSpec`, `VISEME_SVG_PATHS`, `steppedTime`, `createPRNG`, `smoothstep`, `solve2BoneIK`, `createLimbChain`, `validateRigAnatomy`, `evaluateWalkCycle`, `dampedFollowThrough`, `poseBone`, `asymmetricBreath`, `evaluateBlink`, `evaluateEyeSaccade`, `textToViseme`, `injectStudioFilterBank`, `updateMicroShaders`, `updateSpriteCel`, `calcOpticalBlurPx`, `deterministicFlicker`, `handheldFloat`, `createCinemaStage`, `addSteppedCharacterAction`, `populateDepthParticles`, `renderFilmGrain`, `addFourPhaseStrike`

## onuronon_cosmos_cinema.js
Simple figures and paper effects (`simple`). `addForegroundOccluder`, `createVolumetricShaft`, `mountFilmFinish`, `cosmosDissolve`

## onuronon_dialogue_director.js
Simple figures and paper effects (`simple`). `createDialogueDirector`

## onuronon_global_character.js
Simple figures and paper effects (`simple`). `GLOBAL_DNA_PRESETS`, `solve2BoneLegIK`, `solveNaturalWalk`, `evaluateWhisperLipSync`, `createGlobalCharacter`

## onuronon_looks.js
Archive photos in depth (`photos`). No public list found, open the file.

## onuronon_manim.py
Mathematics and physics (`manim`). `OnurononPalette`, `ease_out_expo`, `ease_in_out_cubic`, `ease_out_back`, `ZoneBox`, `SafeZones`, `configure_vertical_9_16`, `fit_to_zone`, `place_in_zone`, `aabb_overlap_area`, `halo_label`, `clamp_to_bounds`, `resolve_label_overlaps`, `smart_curve_label`, `glow_curve`, `draw_glow_curve`, `live_readout_badge`, `glow_frame`, `glass_card`, `safe_plot`, `plot_ode_trajectory`, `create_phase_vector_field`, `color_tex_tokens`, `make_bengali_tex`, `EquationStepper`, `audit_frame_geometry`, `OnurononMathScene`, `SVGRig`, `load_svg_rig`, `attach_no_slip_rolling`, `make_spoked_wheel`, `make_gear`, `place_meshing_gear`, `link_meshing_gears`, `make_train_rig`, `VectorHumanRig`, `safe_traced_path`, `compute_fourier_coefficients`, `make_fourier_epicycles`, `make_optics_lens_bench`, `make_double_slit_demo`, `make_eigen_matrix_panel`, `plot_lorenz_3d`, `Onuronon3DScene`, `softmax_probs`, `signed_value_color`, `make_numeric_embedding`, `make_weight_matrix`, `RandomizeMatrixEntries`, `make_neural_network`, `animate_forward_pass`, `make_attention_diagram`, `animate_context_flow`, `make_softmax_bars`, `SpringMassRig`, `make_rotating_phasor_panel`, `make_bloch_sphere_3d`

## onuronon_maps.js
Maps and routes (`maps`). `createGeoMap`, `evalCameraSegment`, `evalEase`, `toBengaliDigits`, `isBengali`

## onuronon_mesh_rig.js
Simple figures and paper effects (`simple`). `drawTexturedTriangle`, `computeSpineRibbonEdges`, `drawSpineMesh`, `evaluateWindRibbon`, `drawPaintedClothRibbon`, `drawSkinnedLimb`, `createProceduralClothCanvas`

## onuronon_mograph.js
Motion graphics (`motion`). `ICONS`, `ELEMENT_STYLES`, `formatNumber`, `animateKineticText`, `animateOdometer`, `createBrushStat`, `animateBrushStat`, `createLineAreaChart`, `animateLineAreaChart`, `createDepthBarChart`, `animateDepthBarChart`, `createFlowPipeline`, `animateFlowPipeline`, `createCalloutAnnotation`, `animateCallout`, `createComparisonArc`, `animateComparisonArc`, `createTimelineGrid`, `animateTimelineGrid`, `createIconBreakdown`, `animateIconBreakdown`, `createSplitPanels`, `animateSplitPanels`, `createUIWindow`, `createAnimatedCursor`, `animateCursorMove`, `animateTyping`, `animateUIToggle`, `animateUIScroll`, `popToast`, `createInfiniteWorld`, `transitionScene`, `enterElement`, `exitElement`, `choreographStage`, `injectLiquidGlassFilters`, `createLiquidGlassCard`, `animateLiquidSheen`, `createLiquidGlassDock`, `moveLiquidDockThumb`, `createOneTakeCamera`, `morphContainer`, `irisStage`, `injectMaterialFilters`, `evalHyperbolicZoomPan`, `createLogScaleCamera`, `createCarrierHalo`, `moveCarrierHalo`, `createCarrierDot`, `moveCarrierDot`, `spawnImpactRipple`, `triggerCollisionBeat`, `animateThermalReveal`, `animateInterferenceRegister`

## onuronon_nature_fx.js
Camera stage, nature, SVG places (`stage`). `ATMOSPHERE_PRESETS`, `sampleWind`, `sampleAtmosphere`, `drawSkyBackdrop`, `drawCloudBank`, `drawGodRays`, `drawWindTree`, `drawGrassField`, `drawWaterSurface`, `drawFlock`, `drawFireflies`, `drawDriftingLeaves`, `getLightningFlash`, `drawLightningBolt`, `drawRainSheet`

## onuronon_studio_lighting.js
Camera stage, nature, SVG places (`stage`). `createSceneLightRig`, `installStudioFilters`

## onuronon_titles.js
Text and captions (`text`). No public list found, open the file.

## onuronon_typography.js
Text and captions (`text`). `isBengali`, `toBengaliDigits`, `wrapMarkerPhrase`, `animateMaskReveal`, `animateTrackingBloom`, `animateMarkerSwipe`, `animateWordPop`, `animateOdometerStat`, `animateEditorialQuote`, `chunkWordCues`, `renderCaptionTrack`

## onuronon_vector2d.js
Camera stage, nature, SVG places (`stage`). `CHARACTER_PRESETS`, `ANATOMY_CANON`, `computeAnatomyMetrics`, `auditProportions`, `buildVectorCharacter`, `buildHistoricalCharacter`, `mountVectorPart`, `attachVectorPortraitHead`, `attachVectorBodyParts`, `attachGraphicNovelVictorianTorso`, `attachGraphicNovelRightFlaskArm`, `attachGraphicNovelRightCompassArm`

## onuronon_vector_hands.js
Simple figures and paper effects (`simple`). `HAND_POSES`, `POSE_ANGLES`, `mountAnatomicalHand`

## onuronon_vector_v5.js
Simple figures and paper effects (`simple`). `evaluateSpringLag`, `springStep`, `solve2BoneLegIK`, `evaluateFullBodyGait`, `attachFullBodyLegs`, `whisperWordToViseme`, `attachPortraitExpressions`, `buildSideProfileLayer`, `spawnCharacter`
