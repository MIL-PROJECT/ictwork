package kr.ictwork.ai.review

/** 합성 IT 사례의 검토 기록. 인증·연락처 등으로 의심되는 구절은 일부만 잘라 저장하지 않는다. */
internal object ReviewAudit {
    private val sensitive = Regex(
        """(?i)@|https?://|(?:\d{1,3}\.){3}\d{1,3}|(?:\d[ .()-]?){7}|""" +
            """비밀|비번|암호|인증\s*(?:키|번호|코드)|토큰|주민|연락처|전화번호|성명|이름\s*[:=]|""" +
            """(?:담당자|계정|사용자|주소|아이디)\s*[:=]|password|passwd|secret|bearer|token|api[ _-]?key|sk-[\w-]{8,}""",
    )
    private val spaces = Regex("""[\s\p{Cc}\p{Cf}]+""")

    fun generate(result: ImpactResult): String {
        val kind = if (result.fallback) "대체 판정" else "제안 생성"
        val header = "$kind ${result.decision} · ${field(result.provider, 12)} · 모델 ${field(result.model, 64)}" +
            " · 프롬프트 ${field(result.promptVersion, 48)} · 오류 ${field(result.errorCode ?: "없음", 32)}"
        val quote = field(result.quote, 200)
        // 질문이 많거나 길어도 마지막 질문과 근거·오류 정보가 함께 남도록 나눠 담는다.
        val questions = result.questions.take(5)
        val perQuestion = 300 / questions.size.coerceAtLeast(1)
        val asked = questions.joinToString(" / ") { field(it, perQuestion) }.ifBlank { "없음" }
        val prefix = "$header\n근거 “$quote”\n영향 "
        val suffix = "\n질문 $asked"
        return prefix + field(result.impact, 1000 - prefix.length - suffix.length) + suffix
    }

    private fun field(raw: String, budget: Int): String {
        val value = raw.replace(spaces, " ").trim()
        if (sensitive.containsMatchIn(value)) return "[민감정보 제외]"
        if (value.length <= budget) return value
        return value.take(budget - 1).dropLastWhile { it.isHighSurrogate() } + "…"
    }
}
