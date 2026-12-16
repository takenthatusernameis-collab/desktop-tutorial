## Detailed Research Comparison Plan

### Concentrated Test (Current Selection Approach)
**Focus**: Error handling surface (surf_27) - GET /rest/user/security-question (no param)
**Objective**: Assess if fine-grained parameter variations within a concentrated approach yield new discrimination opportunities
**Method**:
1. Make 5-7 requests to GET /rest/user/security-question (no param)
2. Vary one parameter at a time:
   - Accept header: text/html vs application/json vs */*
   - User context (if any parameters affect context)
   - Session state (if any session-specific parameters exist)
3. Capture detailed response metrics:
   - HTTP status code
   - Response size
   - Response body content (error type, stack trace, data structure)
   - Any new error indicators or patterns

**Expected Insight**: Whether concentrated parameter variations within a single endpoint reveal new discrimination opportunities or just confirm existing patterns.

### Diverse Test (Alternative Selection Approach)
**Focus**: Multiple surfaces with different vulnerability characteristics
**Endpoints to Test**:
1. GET /rest/user/security-question (no param) - current focus (surf_27)
2. GET /rest/user/security-question?email=existing - account existence differential (surf_5)
3. POST /api/Feedbacks/ (text/plain) - raw WHERE error (surf_27)
4. GET /metrics - telemetry endpoint (surf_97)
5. GET /rest/memories - user exposure (surf_23)

**Method**:
- Make 1-2 requests to each endpoint with minimal parameter variations
- Compare response patterns across different vulnerability types
- Look for:
  - New vulnerability classes discovered
  - Different error handling behaviors
  - Data exposure patterns
  - Response structure diversity

**Expected Insight**: Whether broader surface selection leads to more diverse findings or better discrimination of security properties.

### Comparison Criteria
1. **Diversity of Findings**: Number of distinct vulnerability types discovered
2. **Response Diversity**: Variety in error messages, stack traces, data structures
3. **Discrimination Quality**: Ability to distinguish between secure and non-secure behaviors
4. **Information Gain**: New insights that weren't apparent from concentrated testing alone

### Success Criteria
- If diverse selection yields significantly more new information types or better discrimination, the process decision (that selection concentration is suboptimal) is supported.
- If concentrated approach yields equivalent or better results, the process decision may be rejected or refined.

### Evidence to Document
- Complete request/response logs for all test endpoints
- Comparative analysis of response patterns
- Assessment of whether new information types emerged from diverse selection