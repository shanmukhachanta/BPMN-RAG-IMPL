# Camunda Workflow Generator - Architecture Documentation

## Overview

This system generates valid Camunda 8.5 BPMN XML workflows from natural language descriptions using **Retrieval Augmented Generation (RAG)** with Ollama LLMs running locally.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        USER INPUT                                │
│  "Build me a workflow with user task, service task, script task" │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   WORKFLOW GENERATOR                             │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 1. Element Extraction                                     │   │
│  │    - Identify BPMN elements (user task, service task)    │   │
│  │    - Extract requirements and configurations             │   │
│  └──────────────────────────────────────────────────────────┘   │
│                             │                                    │
│                             ▼                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 2. RAG Retrieval (ChromaDB)                              │   │
│  │    - Query documentation by element type                 │   │
│  │    - Retrieve XML examples                               │   │
│  │    - Get requirements and best practices                 │   │
│  └──────────────────────────────────────────────────────────┘   │
│                             │                                    │
│                             ▼                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 3. Context Formatting                                     │   │
│  │    - Format retrieved docs for LLM                       │   │
│  │    - Organize by element type and category               │   │
│  └──────────────────────────────────────────────────────────┘   │
│                             │                                    │
│                             ▼                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 4. LLM Generation (Ollama)                               │   │
│  │    - System prompt: Camunda 8.5 expert                   │   │
│  │    - User prompt: Request + Context                      │   │
│  │    - Generate BPMN XML                                   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                             │                                    │
│                             ▼                                    │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ 5. XML Extraction & Validation                           │   │
│  │    - Extract XML from response                           │   │
│  │    - Validate structure                                  │   │
│  │    - Check required elements                             │   │
│  └──────────────────────────────────────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    VALID BPMN XML OUTPUT                         │
│              Ready for Camunda Modeler Import                    │
└─────────────────────────────────────────────────────────────────┘
```

## Components

### 1. Documentation Layer (`data/`)

**Purpose**: Store Camunda 8.5 BPMN element documentation

**Structure**:
```json
{
  "knowledge_base": {
    "source": "Camunda 8.5 Official Documentation",
    "element": "user_task",
    "version": "8.5"
  },
  "documents": [
    {
      "id": "doc_user_task_definition",
      "content": "Detailed documentation...",
      "metadata": {
        "type": "documentation",
        "doc_category": "element_definition",
        "element_type": "user_task",
        "camunda_version": "8.5"
      }
    }
  ]
}
```

**Files**:
- `userTask.json` - User task documentation and XML examples
- `serviceTask.json` - Service task documentation and XML examples
- Add more: `scriptTask.json`, `gateway.json`, `events.json`, etc.

### 2. Chunking Layer (`camunda_chunker.py`)

**Purpose**: Process documentation into optimized chunks for RAG

**Strategy**:
- **No splitting**: Each document is a complete chunk
- **Metadata preservation**: All metadata retained
- **Context enrichment**: Knowledge base info added to each chunk

**Why this approach?**
- BPMN documentation is already well-structured
- XML examples should not be split
- Each document is self-contained and focused
- Better retrieval accuracy with complete context

### 3. Vector Database Layer (`chromadb_manager.py`)

**Purpose**: Store and retrieve documentation using semantic search

**Technology**: ChromaDB with Ollama embeddings

**Key Features**:
- **Embedding Model**: `nomic-embed-text` (best for Ollama)
- **Persistent storage**: `./chroma_db/`
- **Metadata filtering**: Query by element type
- **Semantic search**: Find relevant docs by meaning, not just keywords

**Operations**:
- `add_chunks()` - Index documentation with embeddings
- `query()` - Semantic search across all docs
- `query_by_element_type()` - Filtered search by BPMN element

### 4. Prompt Engineering Layer (`prompt_templates.py`)

**Purpose**: Craft effective prompts for XML generation

**System Prompt**:
- Defines role: "Camunda 8.5 BPMN expert"
- Sets constraints: Valid XML only, no explanations
- Lists requirements: Namespaces, Zeebe extensions, etc.

**Workflow Generation Prompt**:
- User request
- Retrieved documentation context
- Clear instructions for XML generation

**Key Principles**:
- **Specificity**: Exact version (8.5), exact requirements
- **Examples**: Context includes XML examples
- **Constraints**: Output format strictly defined
- **Temperature**: Low (0.1) for deterministic output

### 5. Generation Layer (`workflow_generator.py`)

**Purpose**: Orchestrate RAG pipeline and LLM interaction

**Pipeline**:

1. **Element Extraction**
   - Parse user request for BPMN elements
   - Identify: user task, service task, script task, etc.

2. **Documentation Retrieval**
   - Query ChromaDB for each element type
   - Retrieve 8-10 most relevant documents
   - Prioritize XML examples and requirements

3. **Context Formatting**
   - Format retrieved docs for LLM consumption
   - Organize by element type and category
   - Include metadata for context

4. **LLM Generation**
   - Call Ollama with system + user prompt
   - Use low temperature (0.1) for consistency
   - Allow long output (4096 tokens) for complex workflows

5. **XML Extraction**
   - Remove markdown formatting if present
   - Extract pure XML content
   - Clean and validate structure

6. **Validation**
   - Check required namespaces
   - Verify Zeebe extension elements
   - Validate element-specific requirements

### 6. Application Layer

#### `setup_database.py`
**Purpose**: One-time setup to index documentation

**Process**:
1. Load JSON documentation files
2. Chunk documents (preserving structure)
3. Generate embeddings using Ollama
4. Store in ChromaDB
5. Verify with test query

**Usage**:
```bash
python3 setup_database.py          # Initial setup
python3 setup_database.py --reset  # Re-index from scratch
```

#### `generate_workflow.py`
**Purpose**: Main application for workflow generation

**Modes**:

1. **Interactive Mode** (no arguments)
   - Continuous conversation
   - Generate multiple workflows
   - Preview and save options

2. **Single Generation** (with arguments)
   - One-shot generation
   - Direct command line usage
   - Auto-save output

**Usage**:
```bash
# Interactive
python3 generate_workflow.py

# Single generation
python3 generate_workflow.py "Create workflow with user task and service task"
```

## RAG Strategy

### Why RAG for Camunda Workflows?

1. **Accuracy**: LLMs alone hallucinate invalid XML
2. **Version-specific**: Ensures Camunda 8.5 compliance
3. **Examples**: Provides concrete XML patterns
4. **Requirements**: Enforces mandatory elements
5. **Best practices**: Includes documentation guidance

### Retrieval Strategy

**Multi-query approach**:
- Extract element types from user request
- Query separately for each element type
- Combine results for comprehensive context

**Metadata filtering**:
- Filter by `element_type` (user_task, service_task)
- Filter by `doc_category` (xml_example, requirement)
- Prioritize recent/relevant docs

**Ranking**:
- Semantic similarity (embedding distance)
- Element type match
- Document category (examples > definitions)

### Context Window Management

**Challenges**:
- LLM context limits
- Multiple elements in one workflow
- Detailed documentation

**Solutions**:
- Retrieve 8-10 most relevant docs
- Prioritize XML examples
- Truncate long documents if needed
- Focus on element-specific context

## Model Selection

### Embedding Model: `nomic-embed-text`

**Why?**
- Best open-source embedding model for Ollama
- 768-dimensional embeddings
- Optimized for semantic search
- Fast inference
- Good accuracy for technical documentation

**Alternatives**:
- `all-minilm` - Faster, less accurate
- `mxbai-embed-large` - More accurate, slower

### LLM Model: `llama3.1`

**Why?**
- Excellent code generation capabilities
- Follows instructions well
- Good with structured output (XML)
- 8B parameter version runs on consumer hardware
- Strong reasoning for complex workflows

**Alternatives**:
- `codellama` - Specialized for code, good for XML
- `mistral` - Fast, good quality
- `llama3.1:70b` - Higher quality, needs more RAM
- `qwen2.5-coder` - Excellent for code generation

**Recommendation**: Start with `llama3.1`, upgrade to `llama3.1:70b` or `qwen2.5-coder` if quality issues

## Prompt Engineering Strategy

### System Prompt Design

**Role Definition**:
```
"You are an expert Camunda 8.5 BPMN workflow architect"
```
- Sets expertise level
- Specifies exact version
- Establishes authority

**Critical Rules**:
- Generate ONLY valid XML
- No explanations, no markdown
- Follow BPMN 2.0 spec exactly
- Use correct Zeebe extensions

**Output Format**:
- Explicit: "Return ONLY the XML"
- No ambiguity about format
- Prevents LLM from adding commentary

### User Prompt Design

**Structure**:
1. User request (natural language)
2. Retrieved documentation (context)
3. Explicit instructions

**Context Formatting**:
```
--- Document 1 (user_task - xml_example) ---
[Full document content]

--- Document 2 (service_task - xml_example) ---
[Full document content]
```

**Benefits**:
- Clear separation of documents
- Metadata visible to LLM
- Easy to reference specific examples

### Temperature Settings

**Generation**: 0.1 (very low)
- Deterministic output
- Consistent XML structure
- Reduces hallucination
- Follows examples closely

**When to increase**:
- Creative workflow design
- Multiple valid approaches
- User wants variations

## Validation Strategy

### Structural Validation

**Required Elements**:
- `<bpmn:definitions>` with namespaces
- `<bpmn:process>` with executable="true"
- Start and end events
- Valid sequence flows

**Namespace Validation**:
- `xmlns:bpmn` - BPMN 2.0
- `xmlns:zeebe` - Zeebe extensions
- `xmlns:bpmndi` - Diagram interchange
- `xmlns:dc` - Diagram common

### Element-Specific Validation

**User Task**:
- Must have `<zeebe:userTask />`
- Must have `<zeebe:assignmentDefinition />`
- Assignment must specify assignee, candidateUsers, or candidateGroups

**Service Task**:
- Must have `<zeebe:taskDefinition type="..." />`
- Type attribute must be non-empty
- Optional: retries, headers, ioMapping

**Script Task**:
- Implemented as service task
- Must have job type
- Should have appropriate headers

### Future Enhancements

**XML Schema Validation**:
- Validate against BPMN 2.0 XSD
- Validate against Zeebe extension XSD
- Use `lxml` for schema validation

**Semantic Validation**:
- Check for unreachable elements
- Validate gateway conditions
- Check variable references

## Scalability Considerations

### Adding More Elements

**To add new BPMN elements**:

1. Create documentation JSON (e.g., `gateway.json`)
2. Follow existing structure
3. Include:
   - Element definition
   - XML examples (basic, standard, advanced)
   - Requirements
   - Best practices
4. Add to `setup_database.py` file list
5. Re-run setup: `python3 setup_database.py --reset`

### Performance Optimization

**Embedding Generation**:
- Batch processing for large docs
- Cache embeddings
- Use GPU if available (Ollama supports)

**Query Optimization**:
- Limit results (8-10 docs)
- Use metadata filtering
- Pre-filter by element type

**LLM Inference**:
- Use quantized models (Q4, Q5)
- Batch requests if possible
- Consider GPU acceleration

### Multi-User Deployment

**For production use**:

1. **API Layer**: Wrap in FastAPI/Flask
2. **Queue System**: Redis/Celery for async processing
3. **Caching**: Cache common workflows
4. **Rate Limiting**: Prevent abuse
5. **Authentication**: User management
6. **Monitoring**: Track generation quality

## Error Handling

### Common Issues

**1. Ollama Not Running**
```
Error: Connection refused
Solution: ollama serve
```

**2. Model Not Available**
```
Error: Model not found
Solution: ollama pull llama3.1
        ollama pull nomic-embed-text
```

**3. Database Not Found**
```
Error: Database not found
Solution: python3 setup_database.py
```

**4. Invalid XML Generated**
```
Error: Missing required elements
Solution: Check validation output
         Refine user request
         Add more examples to docs
```

### Debugging

**Enable Verbose Mode**:
```python
result = generator.generate_workflow(
    user_request=request,
    verbose=True  # Shows retrieval and generation steps
)
```

**Check Retrieved Context**:
```python
print(result['retrieved_docs'])  # See what docs were used
```

**Inspect Raw LLM Output**:
```python
print(result['raw_response'])  # See LLM output before XML extraction
```

## Best Practices

### Documentation Quality

**For best results**:
- Include multiple XML examples per element
- Show basic, standard, and advanced usage
- Document all required attributes
- Include common pitfalls
- Provide use cases

### User Request Clarity

**Good requests**:
- "Create a workflow with a user task for approval assigned to managers group, followed by a service task to send email notification"
- "Build an order processing workflow: user task for order review, service task for payment processing, and service task for inventory update"

**Poor requests**:
- "Make a workflow" (too vague)
- "Do the thing" (no context)

### Prompt Iteration

**If output quality is poor**:
1. Check retrieved context (relevant docs?)
2. Refine system prompt (more specific?)
3. Add more examples to documentation
4. Try different LLM model
5. Adjust temperature

## Future Enhancements

### Short Term
- [ ] Add more BPMN elements (gateways, events, subprocesses)
- [ ] XML schema validation
- [ ] Workflow visualization preview
- [ ] Export to Camunda Modeler format

### Medium Term
- [ ] Multi-turn conversation (refinement)
- [ ] Workflow templates library
- [ ] Integration with Camunda API (deploy directly)
- [ ] Workflow testing suggestions

### Long Term
- [ ] Visual workflow builder integration
- [ ] Process mining integration
- [ ] Optimization suggestions
- [ ] Multi-language support

## Conclusion

This architecture provides a robust, scalable foundation for generating Camunda workflows using RAG and local LLMs. The key strengths are:

1. **Accuracy**: RAG ensures version-specific, valid XML
2. **Privacy**: Runs entirely locally with Ollama
3. **Extensibility**: Easy to add new elements
4. **Quality**: Combines LLM creativity with documentation precision
5. **Usability**: Simple CLI interface, easy to integrate

The system is production-ready for internal use and can be extended for broader deployment with API layer and authentication.
