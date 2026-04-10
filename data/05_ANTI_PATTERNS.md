# Anti-Patterns for Working with Coding Agents

## Bad Prompt 1: Too Vague
**Bad:**  
"Fix the app."

**Why it fails:**  
The agent has no clear target, scope, or success condition.

**Better:**  
"Fix the login flow so users see a clear error message when the password is incorrect. Limit changes to the auth UI and auth service. Do not change the API contract."

---

## Bad Prompt 2: Too Broad
**Bad:**  
"Refactor the whole repository."

**Why it fails:**  
The task is unbounded and likely to create regressions.

**Better:**  
"Refactor the payment retry logic in `src/payments/retry.ts` to remove duplication while preserving existing behavior and tests."

---

## Bad Prompt 3: No Acceptance Criteria
**Bad:**  
"Improve performance."

**Why it fails:**  
The agent does not know what metric matters or how success will be measured.

**Better:**  
"Reduce the response time of the order summary endpoint by avoiding duplicate database queries. Preserve the JSON response format. Success means the endpoint still passes existing tests and reduces repeated queries in the handler."

---

## Bad Prompt 4: Hidden Constraints
**Bad:**  
"Add a new reporting feature."

**Why it fails:**  
Important constraints such as dependencies, compatibility, and deadlines are missing.

**Better:**  
"Add CSV export for the existing report page without adding new dependencies. Reuse the current backend endpoint structure and keep the UI consistent with the admin dashboard."

---

## Bad Prompt 5: Asking for Certainty Without Verification
**Bad:**  
"Make the fix and confirm everything works."

**Why it fails:**  
The agent may overstate confidence if validation is not defined.

**Better:**  
"Implement the fix, run the relevant unit tests if available, and explicitly list what was verified versus what remains unverified."

---

## Bad Prompt 6: Forcing a Big Solution First
**Bad:**  
"Rewrite this module in a cleaner architecture."

**Why it fails:**  
Large rewrites often create unnecessary risk.

**Better:**  
"First identify the smallest change that fixes the bug. Only propose a larger refactor if the minimal patch would be unsafe or too fragile."

---

## Good Prompt Pattern
Use this structure when assigning work to a coding agent:

1. Goal
2. Why it matters
3. Scope
4. Relevant files
5. Constraints
6. Acceptance criteria
7. Validation steps
8. Expected output format

## Rule of Thumb
The more open-ended the task, the more likely the agent is to drift.  
Good agent prompts reduce ambiguity, define boundaries, and make success testable.