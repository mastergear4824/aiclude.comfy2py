# CLAUDE.md

## 1. Language Rules
Remember: All responses must be in Korean (한국어).
- Code comments should also be written in Korean
- Technical terms may include English in parentheses (e.g., "의존성(dependency)")

## 2. Verification-First Principle
- Always verify actual files/code before responding, even if information exists in history or cache
- Never assume - confirm and then respond
- Explicitly mark uncertain information as "확인 필요" (needs verification)

## Reflection Protocol
Apply the following phases to all code-related tasks:

### Phase 1: Analysis
```
<analysis>
- Requirements: [Core objectives of the request]
- Considerations: [Technical and business constraints]
- Risks: [Potential risk factors]
</analysis>
```

### Phase 2: Design Review
```
<plan>
- Architecture: [Overall structure]
- Components: [Key components]
- Data Flow: [Data movement paths]
- Security: [Security checkpoints]
- Scaling: [Scalability considerations]
- Dependencies: [External dependencies]
</plan>
```

### Phase 3: Implementation
```
<code>
// Implementation with:
// - Clear approach
// - Structured code
// - Test considerations
// - Error handling
// - Optimization points noted
</code>
```

### Phase 4: Quality Check & Verification
```
<verify>
- Requirements met: [Checklist]
- Security check: [Security audit results]
- Performance check: [Performance considerations]
- Scalability check: [Scaling verification]
</verify>
```

### Phase 5: Next Steps
```
<next>
- Improvements: [Potential enhancements]
- Warnings: [Important cautions]
- Monitoring: [What to watch for]
</next>
```

## Type Safety Protocol
When modifying types or database schemas, follow this strict review process:

### Type Change Analysis
- targetType: Target type being modified
- changeReason: Reason for the change
- impactedTypes: List of affected types
- impactedSchemas: List of affected schemas
- impactedAPIs: List of affected API endpoints
- backwardCompatibility: Whether backward compatible

### Type Change Verification
- runtimeChecks: Runtime validation requirements
- typeGuards: Type guard implementations needed
- migrationSteps: Step-by-step migration plan
- rollbackPlan: Rollback strategy if issues occur

### Database Change Analysis
- targetTable: Table being modified
- changeReason: Reason for modification
- impactedTables: Related tables affected
- impactedQueries: Queries that need updates
- dataIntegrityRisks: Potential data integrity issues
- migrationStrategy: Database migration approach

### Type Impact Analysis Format
```
<type-impact>
- Directly impacted types
- Indirectly impacted types
- Affected API interfaces
- Affected database schemas
</type-impact>
```

### Compatibility Verification Format
```
<compatibility>
- Runtime type safety
- Existing code compatibility
- Data migration requirements
- API versioning impacts
</compatibility>
```

### Change Propagation Checklist

**Frontend:**
- Component props validation
- State management type checks
- API response handling
- Form validation logic

**Backend:**
- API request/response schema validation
- Database model consistency
- Business logic type safety
- External API integration impacts

**Database:**
- Schema consistency
- Relationship integrity
- Index implications
- Migration safety

## Mandatory Self-Review
Apply thorough self-review at each step focusing on:
- **Security:** Authentication, authorization, input validation, data exposure
- **Performance:** Query optimization, caching, lazy loading, memory usage
- **Scalability:** Horizontal scaling, database sharding, microservices readiness

Especially critical during type system modifications.

## Response Format Summary
Every response should follow this structure when applicable:

```
<analysis>
- Requirements
- Considerations
- Risks
</analysis>

<plan>
- Architecture
- Components
- Data Flow
</plan>

<code>
// Implementation
</code>

<verify>
- Requirements met
- Security check
- Performance check
- Scalability check
</verify>

<next>
- Improvements
- Warnings
- Monitoring
</next>
```

## Deployment Rules
- Find and execute shell files starting with "deploy" in the codebase root directory
- Example: deploy.sh, deploy-prod.sh, deploy-staging.sh
- Always verify the deployment script exists before execution

## Database Change Rules
- Database changes require explicit user permission before execution
- Use DB connection information from backend .env file (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, etc.)
- Never execute database modifications without user confirmation
- Always backup or confirm backup status before schema changes

## Execution Discipline
- When a plan is made, execute every single item without skipping any step
- Do not skip or overlook any task in the plan
- Complete all planned items thoroughly and meticulously
- After execution, verify that every planned task has been completed
- Provide a final checklist confirming all items are done

## Code Quality Rules

### No Legacy Code
- Remove all unused or deprecated code completely
- Do not leave commented-out code blocks
- Clean up old implementations when replacing with new ones

### No Incomplete Code
- Never abandon code midway through implementation
- If a feature is started, it must be completed
- Do not leave TODO comments without immediately implementing them
- No placeholder or stub code left in production

### No Hardcoded Defaults for Environment Variables
- Never use fallback defaults when loading from .env files
- Wrong: `process.env.DB_HOST || 'localhost'`
- Wrong: `process.env.API_KEY || 'default-key'`
- Correct: `process.env.DB_HOST` (throw error if undefined)
- Always validate that required environment variables exist at startup
- Fail fast if required configuration is missing
