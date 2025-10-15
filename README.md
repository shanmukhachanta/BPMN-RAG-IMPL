# Camunda Workflow Generator

**AI-Powered BPMN Workflow Generation for Camunda 8.5**

Generate production-ready Camunda BPMN workflows from natural language using RAG (Retrieval Augmented Generation) with local Ollama LLMs.

## 🎯 What This Does

Transform natural language requests into valid Camunda 8.5 BPMN XML:

**Input**: "Build me a workflow with a user task for approval and a service task to send email"

**Output**: Complete, valid BPMN XML ready to import into Camunda Modeler

## ✨ Features

- **RAG-Powered Generation**: Retrieves relevant Camunda documentation for accurate XML
- **Local LLM**: Runs entirely on your machine using Ollama (privacy-first)
- **Camunda 8.5 Compliant**: Generates valid BPMN with correct Zeebe extensions
- **Smart Retrieval**: Semantic search finds relevant examples and requirements
- **Validation**: Checks generated XML for required elements and structure
- **Interactive & CLI Modes**: Use interactively or via command line
- **Extensible**: Easy to add more BPMN elements (gateways, events, etc.)

## 🏗️ Architecture

```
User Request → Element Extraction → RAG Retrieval (ChromaDB) 
→ Context Formatting → LLM Generation (Ollama) 
→ XML Extraction → Validation → Valid BPMN XML
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed architecture documentation.

## 📁 Project Structure

```
.
├── data/
│   ├── userTask.json         # User task documentation & examples
│   └── serviceTask.json      # Service task documentation & examples
├── chroma_db/                # Vector database (created after setup)
├── generated_workflows/      # Generated BPMN files (created on save)
│
├── camunda_chunker.py        # Documentation chunking
├── chromadb_manager.py       # Vector database management
├── prompt_templates.py       # LLM prompt templates
├── workflow_generator.py     # RAG pipeline & generation
│
├── setup_database.py         # One-time setup script
├── generate_workflow.py      # Main application
│
├── requirements.txt          # Python dependencies
├── ARCHITECTURE.md           # Detailed architecture docs
└── README.md                 # This file
```

## 🚀 Quick Start

### Prerequisites

1. **Python 3.9+**
2. **Ollama** installed and running

Install Ollama:
```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows: Download from https://ollama.com
```

### Step 1: Install Dependencies

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python packages
pip install -r requirements.txt
```

### Step 2: Install Ollama Models

```bash
# Start Ollama (if not running)
ollama serve

# In a new terminal, pull required models
ollama pull llama3.1              # LLM for generation
ollama pull nomic-embed-text      # Embedding model
```

**Alternative LLM Models** (optional, for better quality):
```bash
ollama pull qwen2.5-coder         # Excellent for code generation
ollama pull codellama             # Specialized for code
ollama pull mistral               # Fast and efficient
```

### Step 3: Setup Database

Index the Camunda documentation into ChromaDB:

```bash
python3 setup_database.py
```

This will:
- Load documentation from `data/userTask.json` and `data/serviceTask.json`
- Generate embeddings using Ollama
- Store in ChromaDB at `./chroma_db/`
- Run a test query to verify

**Expected output**: ~30 documents indexed (15 per file)

### Step 4: Generate Workflows!

**Interactive Mode**:
```bash
python3 generate_workflow.py
```

**Single Generation**:
```bash
python3 generate_workflow.py "Create a workflow with user task for approval and service task to send email"
```

## 💡 Usage Examples

### Example 1: Simple Approval Workflow

**Request**:
```
Create a workflow with a user task for document approval assigned to managers group
```

**Generated XML** (simplified):
```xml
<bpmn:userTask id="Activity_Approval" name="Approve Document">
  <bpmn:extensionElements>
    <zeebe:assignmentDefinition candidateGroups="managers" />
    <zeebe:userTask />
  </bpmn:extensionElements>
</bpmn:userTask>
```

### Example 2: Multi-Step Workflow

**Request**:
```
Build a workflow with:
1. User task for order review assigned to sales team
2. Service task to process payment with 5 retries
3. Service task to send confirmation email
```

**Result**: Complete BPMN with all three tasks, proper sequence flows, start/end events

### Example 3: Advanced Configuration

**Request**:
```
Create a user task with form definition formId='order-form', 
assigned to specific user john.doe, with due date expression
```

**Result**: User task with form integration and dynamic assignment

## 🎛️ Configuration

### Change LLM Model

Edit `generate_workflow.py`:
```python
LLM_MODEL = "qwen2.5-coder"  # Instead of "llama3.1"
```

**Recommended models**:
- `llama3.1` - Good balance (default)
- `qwen2.5-coder` - Best for code/XML generation
- `codellama` - Fast, code-focused
- `mistral` - Fast, general purpose

### Change Embedding Model

Edit `setup_database.py`:
```python
EMBEDDING_MODEL = "mxbai-embed-large"  # Instead of "nomic-embed-text"
```

### Adjust Retrieval

Edit `workflow_generator.py`:
```python
n_context_docs = 10  # Retrieve more context (default: 8)
temperature = 0.05   # More deterministic (default: 0.1)
```

## 📚 Adding More BPMN Elements

Currently supports: **User Task**, **Service Task**

To add more elements (gateways, events, script tasks, etc.):

### 1. Create Documentation JSON

Create `data/gateway.json` following the same structure as `userTask.json`:

```json
{
  "knowledge_base": {
    "source": "Camunda 8.5 Official Documentation",
    "element": "exclusive_gateway",
    "version": "8.5"
  },
  "documents": [
    {
      "id": "doc_gateway_definition",
      "content": "Gateway documentation...",
      "metadata": {
        "element_type": "exclusive_gateway",
        "doc_category": "element_definition"
      }
    },
    {
      "id": "xml_gateway_basic",
      "content": "Gateway XML example...",
      "metadata": {
        "element_type": "exclusive_gateway",
        "doc_category": "xml_example"
      }
    }
  ]
}
```

### 2. Add to Setup

Edit `setup_database.py`:
```python
JSON_FILES = [
    "data/userTask.json",
    "data/serviceTask.json",
    "data/gateway.json",  # Add this
]
```

### 3. Re-index

```bash
python3 setup_database.py --reset
```

## 🔍 Validation

The system validates generated XML for:

- ✅ Required namespaces (bpmn, zeebe, bpmndi, dc)
- ✅ Process definition with executable="true"
- ✅ User task requirements (zeebe:userTask, zeebe:assignmentDefinition)
- ✅ Service task requirements (zeebe:taskDefinition with type)
- ✅ Valid XML structure

**Future**: XML schema validation against BPMN 2.0 XSD

## 🐛 Troubleshooting

### "Error: Connection refused"
**Cause**: Ollama not running  
**Solution**: `ollama serve`

### "Error: Model not found"
**Cause**: Model not downloaded  
**Solution**: `ollama pull llama3.1` and `ollama pull nomic-embed-text`

### "Error: Database not found"
**Cause**: Setup not run  
**Solution**: `python3 setup_database.py`

### Generated XML is invalid
**Causes**:
- Insufficient context retrieved
- LLM hallucination
- Missing documentation

**Solutions**:
1. Check validation output for specific issues
2. Add more examples to documentation
3. Try different LLM model (qwen2.5-coder)
4. Make user request more specific
5. Check retrieved context: `result['retrieved_docs']`

### Slow generation
**Causes**:
- Large LLM model
- CPU-only inference

**Solutions**:
1. Use smaller model: `mistral` instead of `llama3.1`
2. Use quantized model: `llama3.1:q4_0`
3. Enable GPU acceleration (Ollama supports CUDA/Metal)

## 🎯 Best Practices

### Writing Good Requests

**Good**:
- "Create a workflow with user task for approval assigned to managers, followed by service task to send email with 3 retries"
- "Build order processing: user task for review, service task for payment, service task for inventory"

**Bad**:
- "Make a workflow" (too vague)
- "Do the approval thing" (unclear)

### Documentation Quality

For best results, include in your JSON docs:
- Multiple XML examples (basic, standard, advanced)
- All required attributes documented
- Common use cases
- Pitfalls and gotchas

### Prompt Engineering

The system uses carefully crafted prompts. To improve:
1. Edit `prompt_templates.py`
2. Adjust system prompt for stricter rules
3. Modify temperature in `workflow_generator.py`

## 📊 Performance

**Setup (one-time)**:
- Indexing 30 docs: ~2-3 minutes
- Depends on: Embedding model, hardware

**Generation**:
- Simple workflow: 5-10 seconds
- Complex workflow: 10-20 seconds
- Depends on: LLM model, context size, hardware

**Hardware recommendations**:
- Minimum: 8GB RAM, CPU
- Recommended: 16GB RAM, GPU
- Optimal: 32GB RAM, GPU (for larger models)

## 🔐 Privacy & Security

**Fully Local**:
- All processing on your machine
- No external API calls
- No data sent to cloud
- Ollama runs locally

**Production Considerations**:
- Add authentication if exposing as API
- Validate user input
- Rate limiting
- Audit logging

## 🚧 Roadmap

### Short Term
- [ ] Add more BPMN elements (gateways, events, subprocesses)
- [ ] XML schema validation
- [ ] Workflow visualization preview
- [ ] Multi-turn conversation (refinement)

### Medium Term
- [ ] REST API wrapper (FastAPI)
- [ ] Web UI
- [ ] Workflow templates library
- [ ] Direct deployment to Camunda

### Long Term
- [ ] Visual workflow builder integration
- [ ] Process mining integration
- [ ] Optimization suggestions
- [ ] Multi-language support

## 📖 Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)** - Detailed architecture, RAG strategy, model selection
- **Code comments** - Inline documentation in all modules
- **Camunda Docs** - https://docs.camunda.io/docs/8.5/

## 🤝 Contributing

To extend this system:

1. **Add BPMN elements**: Create JSON docs, re-index
2. **Improve prompts**: Edit `prompt_templates.py`
3. **Enhance validation**: Update `workflow_generator.py`
4. **Add features**: Follow existing patterns

## 📝 License

This project is open source and available for educational and commercial use.

## 🙏 Acknowledgments

- **Camunda** - BPMN workflow engine
- **Ollama** - Local LLM runtime
- **ChromaDB** - Vector database
- **LangChain** - RAG framework

---

**Built with ❤️ for the Camunda community**

For questions or issues, check the troubleshooting section or review the architecture documentation.
