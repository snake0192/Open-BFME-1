// 068-frame-pacer — Qualified CPU-Saving Original-Cadence Pacer & Optional
// Experimental 30.000 Hz QPC Pacer (BFME Modern 0.31 Unified Edition).
//
// RVA 0x6BF42 passes the original integer wait limit in ESI.
// Mode 1 yields against that deadline. Sleep overshoot is OS-dependent.
// Mode 2 adds an experimental QPC deadline only for the unscaled 30 FPS case.
typedef unsigned int UnsignedInt;
typedef int Int;

struct QpcTick {
	UnsignedInt lo;
	UnsignedInt hi;
};

typedef Int (__stdcall *QpcFn)(QpcTick *);
typedef void (__stdcall *SleepFn)(UnsignedInt);
typedef char *(__cdecl *GetEnvFn)(const char *);
typedef UnsignedInt (__cdecl *BfmeTimeGetTimeFn)(void);

#define c_qpc               (*(QpcFn *)0x01358EB4)
#define c_qpf               (*(QpcFn *)0x01358EB8)
#define c_sleep             (*(SleepFn *)0x01358F30)
#define c_getenv            (*(GetEnvFn *)0x013593FC)

// Verified retail clock helper (RVA 0x00105750 -> VA 0x00505750) and globals.
#define c_bfme_time_get_time    ((BfmeTimeGetTimeFn)0x00505750)
#define g_previous_frame_time   (*(UnsignedInt *)0x012ED518)
#define g_clock_frozen          (*(unsigned char *)0x012ED8B0)
#define g_the_network           (*(void **)0x012F7714)
#define g_logic_time_scale_bits (*(UnsignedInt *)0x012A72A4)
#define g_logic_frame_adj_ptr   (*(Int **)0x012A7244)

enum {
	ENGINE_MAX_FPS_OFFSET = 0x08,
	FLOAT_ONE_BITS        = 0x3F800000,

	PACER_MODE_UNINIT   = 0,
	PACER_MODE_DISABLED = -1,
	PACER_MODE_CPU_SAVE = 1,
	PACER_MODE_QPC_30HZ = 2
};

static int s_mode = PACER_MODE_UNINIT;
static UnsignedInt s_qpf = 0;
static UnsignedInt s_sleep_margin = 0;
static int s_has_deadline = 0;
static QpcTick s_deadline = { 0, 0 };
static UnsignedInt s_rem_acc = 0;
static void reset_deadline(void)
{
	s_has_deadline = 0;
	s_rem_acc = 0u;
}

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

static int init_pacer_mode(void)
{
	if (s_mode != PACER_MODE_UNINIT)
		return s_mode;

	const char *env = c_getenv("BFME_MODERN_PACER");
	if (env == 0 || env[0] == '\0' || env[1] != '\0') {
		s_mode = PACER_MODE_DISABLED;
		return s_mode;
	}

	if (env[0] == '1') {
		s_mode = PACER_MODE_CPU_SAVE;
		return s_mode;
	}

	if (env[0] == '2') {
		QpcTick freq = { 0, 0 };
		if (!c_qpf(&freq) || freq.hi != 0u || freq.lo < 100000u) {
			s_mode = PACER_MODE_DISABLED;
			return s_mode;
		}
		s_qpf = freq.lo;
		s_sleep_margin = (s_qpf / 1000u) * 2u + (s_qpf / 2000u);
		s_mode = PACER_MODE_QPC_30HZ;
		return s_mode;
	}

	s_mode = PACER_MODE_DISABLED;
	return s_mode;
}

static void run_cpu_save_original_cadence(UnsignedInt retail_limit_ms)
{
	// Yield CPU with Sleep(1) until <= 2 ms remain in retail's own ms budget,
	// then hand control back to retail's exact `while (now - prev < limit)` loop.
	if (retail_limit_ms <= 3u || retail_limit_ms > 500u)
		return;

	UnsignedInt prev = g_previous_frame_time;
	UnsignedInt yield_until = retail_limit_ms - 2u;
	for (UnsignedInt iter = 0u; iter < 500u; ++iter) {
		if (g_clock_frozen != 0u)
			return;
		UnsignedInt now = c_bfme_time_get_time();
		UnsignedInt elapsed = now - prev;
		if (elapsed >= yield_until)
			return;
		c_sleep(1u);
	}
}

static void run_experimental_qpc_30hz(void *engine, UnsignedInt retail_limit_ms)
{
	Int max_fps = *(Int *)((unsigned char *)engine + ENGINE_MAX_FPS_OFFSET);
	if (max_fps != 30 || retail_limit_ms != 33u ||
	    g_logic_time_scale_bits != FLOAT_ONE_BITS ||
	    g_logic_frame_adj_ptr == 0 || *g_logic_frame_adj_ptr != 0) {
		reset_deadline();
		return;
	}

	QpcTick now = { 0, 0 };
	if (!c_qpc(&now)) {
		reset_deadline();
		return;
	}

	if (!s_has_deadline) {
		s_deadline = now;
		s_has_deadline = 1;
		return;
	}

	UnsignedInt target_ticks = s_qpf / 30u;
	s_rem_acc += s_qpf % 30u;
	if (s_rem_acc >= 30u) {
		s_rem_acc -= 30u;
		++target_ticks;
	}
	QpcTick next = qpc_add32(s_deadline, target_ticks);
	UnsignedInt remaining = qpc_diff_clamped(next, now);
	if (remaining == 0u) {
		UnsignedInt late = qpc_diff_clamped(now, next);
		s_deadline = (late > target_ticks) ? now : next;
		return;
	}

	UnsignedInt max_wait = s_qpf / 2u;
	if (remaining > max_wait) {
		s_deadline = now;
		return;
	}

	for (UnsignedInt iter = 0u; iter < 256u; ++iter) {
		if (remaining > s_sleep_margin)
			c_sleep(1u);
		else
			c_sleep(0u);

		QpcTick cur = { 0, 0 };
		if (!c_qpc(&cur)) {
			reset_deadline();
			return;
		}
		if (qpc_diff_clamped(now, cur) > 0u) {
			reset_deadline();
			return;
		}
		now = cur;
		remaining = qpc_diff_clamped(next, now);
		if (remaining == 0u) {
			s_deadline = next;
			return;
		}
	}

	reset_deadline();
}

// Hook at RVA 0x0006BF42 inside GameEngine::execute.
// EBX holds GameEngine *this; ESI holds retail's integer ms limit.
extern "C" __declspec(dllexport) void __cdecl modern_frame_pacer(void *engine, UnsignedInt retail_limit_ms)
{
	if (engine == 0)
		return;

	int mode = init_pacer_mode();
	if (mode <= 0)
		return;

	// Never alter timing in active multiplayer sessions or when clock is frozen.
	if (g_the_network != 0 || g_clock_frozen != 0u) {
		reset_deadline();
		return;
	}

	if (mode == PACER_MODE_CPU_SAVE) {
		run_cpu_save_original_cadence(retail_limit_ms);
		return;
	}

	if (mode == PACER_MODE_QPC_30HZ) {
		run_experimental_qpc_30hz(engine, retail_limit_ms);
	}
}
