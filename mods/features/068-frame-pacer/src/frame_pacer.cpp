// 068-frame-pacer — Sub-millisecond QPC Precision Frame Pacer & CPU Busy-Wait Eliminator.
//
// Retail BFME 1 (GameEngine::execute, RVA 0x0006BEF7..0x0006BF6B) computes the
// frame limit as truncated integer milliseconds (`(int)(1000.0f / 30.0f) = 33 ms`,
// yielding ~30.30 Hz drift and periodic 60 Hz beat judder) and spins in
// `while (...) { Sleep(0); timeGetTime(); }` for ~25-29 ms per frame, pegging a
// CPU core at 100%.
//
// This CRT-free C++ payload hooks RVA 0x0006BF42 (immediately before the retail
// wait loop, leaving 059-cadence-probe sites 0x6BF4A / 0x6BF50 / 0x6BF6B intact).
// When BFME_MODERN_PACER=1:
// - Requests 1 ms Windows timer resolution once via timeBeginPeriod(1).
// - Uses QueryPerformanceCounter with an exact integer Bresenham remainder
//   accumulator for exact native 30.000 Hz (or m_maxFPS) pacing without altering
//   simulation speed, LogicTimeScale, or multiplayer lockstep.
// - Yields the CPU with Sleep(1) while >2.5 ms remain, then finishes the final
//   <2.5 ms cleanly with Sleep(0) for sub-millisecond frame-time consistency.
// - Re-anchors after stalls >1 frame so loading screens or Alt+Tab never burst
//   or speed up gameplay.
//
// Zero 64-bit compiler intrinsics (__allmul/__alldiv) and zero float CRT helpers.

typedef unsigned int UnsignedInt;
typedef int Int;

struct QpcTick {
	UnsignedInt lo;
	UnsignedInt hi;
};

typedef Int (__stdcall *QpcFn)(QpcTick *);
typedef void (__stdcall *SleepFn)(UnsignedInt);
typedef UnsignedInt (__stdcall *TimePeriodFn)(UnsignedInt);
typedef char *(__cdecl *GetEnvFn)(const char *);

#define c_qpc               (*(QpcFn *)0x01358EB4)
#define c_qpf               (*(QpcFn *)0x01358EB8)
#define c_sleep             (*(SleepFn *)0x01358F30)
#define c_time_begin_period (*(TimePeriodFn *)0x0135953C)
#define c_getenv            (*(GetEnvFn *)0x013593FC)

// Retail pacing globals read by GameEngine::execute (GameEngine_execute.cpp).
#define g_logic_time_scale_bits (*(UnsignedInt *)0x012A72A4)
#define g_logic_frame_adj_ptr   (*(Int **)0x012A7244)

enum {
	ENGINE_MAX_FPS_OFFSET = 0x08,
	FLOAT_ONE_BITS        = 0x3F800000
};

static int s_init_state = 0; // 0 = uninit, 1 = active, -1 = disabled/unavailable
static UnsignedInt s_qpf = 0;
static UnsignedInt s_sleep_margin = 0;
static int s_has_deadline = 0;
static QpcTick s_deadline = { 0, 0 };
static UnsignedInt s_rem_acc = 0;
static UnsignedInt s_last_fps = 0;

static QpcTick qpc_add32(QpcTick a, UnsignedInt delta)
{
	QpcTick r;
	r.lo = a.lo + delta;
	r.hi = a.hi + (r.lo < a.lo ? 1u : 0u);
	return r;
}

static UnsignedInt qpc_diff_clamped(QpcTick later, QpcTick earlier)
{
	if (later.hi < earlier.hi)
		return 0u;
	if (later.hi == earlier.hi && later.lo <= earlier.lo)
		return 0u;
	UnsignedInt d_lo = later.lo - earlier.lo;
	UnsignedInt borrow = (later.lo < earlier.lo) ? 1u : 0u;
	UnsignedInt d_hi = later.hi - earlier.hi - borrow;
	if (d_hi != 0u)
		return 0xFFFFFFFFu;
	return d_lo;
}

static int init_pacer(void)
{
	if (s_init_state != 0)
		return s_init_state == 1;

	const char *env = c_getenv("BFME_MODERN_PACER");
	if (env == 0 || env[0] != '1' || env[1] != '\0') {
		s_init_state = -1;
		return 0;
	}

	QpcTick freq = { 0, 0 };
	if (!c_qpf(&freq) || freq.hi != 0u || freq.lo < 100000u) {
		s_init_state = -1;
		return 0;
	}

	s_qpf = freq.lo;
	// 2.5 ms sleep margin in QPC ticks so Sleep(1) never overshoots the deadline.
	s_sleep_margin = (s_qpf / 1000u) * 2u + (s_qpf / 2000u);
	c_time_begin_period(1u);
	s_init_state = 1;
	return 1;
}

static UnsignedInt compute_target_ticks(Int max_fps, UnsignedInt retail_limit_ms)
{
	// Preserve multiplayer LogicTimeScale or LogicFrameAdjustment verbatim when
	// non-unit, while still yielding CPU cleanly during the wait.
	Int adj = (g_logic_frame_adj_ptr != 0) ? *g_logic_frame_adj_ptr : 0;
	if (g_logic_time_scale_bits != (UnsignedInt)FLOAT_ONE_BITS || adj != 0 ||
	    max_fps < 10 || max_fps > 240) {
		s_rem_acc = 0u;
		s_last_fps = 0u;
		if (retail_limit_ms == 0u || retail_limit_ms > 500u)
			return 0u;
		return (s_qpf / 1000u) * retail_limit_ms;
	}

	UnsignedInt fps = (UnsignedInt)max_fps;
	if (fps != s_last_fps) {
		s_last_fps = fps;
		s_rem_acc = 0u;
	}

	// Exact rational frequency division via Bresenham remainder accumulator:
	// e.g. 10,000,000 / 30 = 333,333 + 10/30 -> exact 30.000000 Hz long-term.
	UnsignedInt ticks = s_qpf / fps;
	s_rem_acc += (s_qpf % fps);
	if (s_rem_acc >= fps) {
		s_rem_acc -= fps;
		ticks += 1u;
	}
	return ticks;
}

// Hook at RVA 0x0006BF42 inside GameEngine::execute.
// EBX holds GameEngine *this; ESI holds retail's integer ms limit.
extern "C" __declspec(dllexport) void __cdecl modern_frame_pacer(void *engine, UnsignedInt retail_limit_ms)
{
	if (engine == 0 || !init_pacer())
		return;

	Int max_fps = *(Int *)((unsigned char *)engine + ENGINE_MAX_FPS_OFFSET);
	UnsignedInt target_ticks = compute_target_ticks(max_fps, retail_limit_ms);
	if (target_ticks == 0u) {
		s_has_deadline = 0;
		return;
	}

	QpcTick now = { 0, 0 };
	if (!c_qpc(&now)) {
		s_has_deadline = 0;
		return;
	}

	if (!s_has_deadline) {
		s_deadline = now;
		s_has_deadline = 1;
		return;
	}

	QpcTick next = qpc_add32(s_deadline, target_ticks);
	UnsignedInt remaining = qpc_diff_clamped(next, now);
	if (remaining == 0u) {
		// Frame ran over budget. Re-anchor if > 1 frame late so load screens
		// or Alt+Tab never burst-catch-up; otherwise keep phase lock.
		UnsignedInt late = qpc_diff_clamped(now, next);
		s_deadline = (late > target_ticks) ? now : next;
		return;
	}

	// Guard against absurd wait (> 500 ms) from clock jump or suspend/resume.
	UnsignedInt max_wait = s_qpf / 2u;
	if (remaining > max_wait) {
		s_deadline = now;
		return;
	}

	// Hybrid wait: Sleep(1) releases the CPU core during bulk wait, then tight
	// Sleep(0) spin finishes the final <2.5 ms cleanly to sub-ms precision.
	for (;;) {
		if (remaining > s_sleep_margin)
			c_sleep(1u);
		else
			c_sleep(0u);

		QpcTick cur = { 0, 0 };
		if (!c_qpc(&cur)) {
			s_has_deadline = 0;
			return;
		}
		// Abort safely if QPC ever stepped backwards.
		if (qpc_diff_clamped(now, cur) > 0u) {
			s_deadline = cur;
			return;
		}
		now = cur;
		remaining = qpc_diff_clamped(next, now);
		if (remaining == 0u)
			break;
	}

	s_deadline = next;
}
