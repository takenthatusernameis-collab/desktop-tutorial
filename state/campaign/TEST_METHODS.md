## Hypothesis to Test
The preceding process decision (that selection concentration is a bottleneck) may be improved by testing whether diverse selection across different response types (500 errors vs 200 responses) yields better discrimination quality.

## Concentrated Test Plan
**Focus**: 500 error triggers only (GET /rest/user/security-question with no param)
**Method**: 
- Make 5-7 requests with minimal variations (Accept headers, session state)
- Analyze if subtle differences in error responses reveal new discrimination opportunities
**Metrics**:
- Response structure differences (stack trace patterns, error codes)
- Consistency of raw error patterns
- Any new discrimination indicators within the same response type

## Diverse Test Plan
**Focus**: Mixed response types (500 errors, 200 responses, different endpoints)
**Method**:
- Test GET /rest/user/security-question (no param) - 500 error
- Test GET /rest/user/security-question?email=existing - 200 response (account existence)
- Test POST /api/Feedbacks/ - raw WHERE error (different surface)
- Compare response diversity across these types
**Metrics**:
- Diversity of response types (error vs success)
- Variety of error messages and data exposures
- New vulnerability indicators discovered

## Expected Outcomes
- Concentrated: May show limited discrimination within 500 error responses
- Diverse: Should reveal broader discrimination potential across response types
- Comparison: Determine if diverse selection improves discrimination quality

## Evidence to Collect
- Complete response details for all test requests (status, size, body)
- Analysis of whether 200 responses provide different discrimination than 500 responses
- Assessment of whether different endpoints yield complementary information