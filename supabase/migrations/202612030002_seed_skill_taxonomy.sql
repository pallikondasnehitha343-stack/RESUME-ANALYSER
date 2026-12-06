-- Seed controlled ESCO-aligned skill taxonomy into public.skill_taxonomy
insert into public.skill_taxonomy (canonical_name, slug, esco_uri, category, subcategory, aliases, description)
values
  ('Python', 'python', 'http://data.europa.eu/esco/skill/python', 'technical', 'programming_languages', '["python","python3","python 3","py"]'::jsonb, 'General-purpose high-level programming language widely used for backend, data science, and NLP.'),
  ('TypeScript', 'typescript', 'http://data.europa.eu/esco/skill/typescript', 'technical', 'programming_languages', '["typescript","ts"]'::jsonb, 'Statically typed superset of JavaScript for scalable web and application development.'),
  ('JavaScript', 'javascript', 'http://data.europa.eu/esco/skill/javascript', 'technical', 'programming_languages', '["javascript","js","ecmascript","es6"]'::jsonb, 'Dynamic scripting language for web interfaces and server-side runtimes.'),
  ('Java', 'java', 'http://data.europa.eu/esco/skill/java', 'technical', 'programming_languages', '["java","java 8","java 11","java 17","jdk"]'::jsonb, 'Object-oriented programming language for enterprise and Android applications.'),
  ('SQL', 'sql', 'http://data.europa.eu/esco/skill/sql', 'technical', 'databases', '["sql","structured query language","tsql","pl/sql"]'::jsonb, 'Declarative language for querying and managing relational databases.'),
  ('React', 'react', 'http://data.europa.eu/esco/skill/react', 'technical', 'web_frontend', '["react","reactjs","react.js","react hooks"]'::jsonb, 'Component-based UI library for building interactive web interfaces.'),
  ('Next.js', 'nextjs', 'http://data.europa.eu/esco/skill/nextjs', 'technical', 'web_frontend', '["next.js","nextjs","next js","app router"]'::jsonb, 'Full-stack React framework supporting server rendering and static generation.'),
  ('FastAPI', 'fastapi', 'http://data.europa.eu/esco/skill/fastapi', 'technical', 'web_backend', '["fastapi","fast api"]'::jsonb, 'High-performance asynchronous Python web framework with automatic OpenAPI schemas.'),
  ('PostgreSQL', 'postgresql', 'http://data.europa.eu/esco/skill/postgresql', 'technical', 'databases', '["postgresql","postgres","psql","supabase postgres"]'::jsonb, 'Open-source object-relational database system.'),
  ('Supabase', 'supabase', 'http://data.europa.eu/esco/skill/supabase', 'tool', 'databases', '["supabase","row level security","rls"]'::jsonb, 'Backend-as-a-Service built on PostgreSQL with Auth, Storage, and RLS.'),
  ('Docker', 'docker', 'http://data.europa.eu/esco/skill/docker', 'tool', 'devops', '["docker","dockerfile","docker compose","containers","containerization"]'::jsonb, 'Platform for packaging and running applications in isolated containers.'),
  ('Kubernetes', 'kubernetes', 'http://data.europa.eu/esco/skill/kubernetes', 'tool', 'devops', '["kubernetes","k8s","helm"]'::jsonb, 'Container orchestration system for automating deployment and scaling.'),
  ('Amazon Web Services (AWS)', 'aws', 'http://data.europa.eu/esco/skill/aws', 'tool', 'cloud', '["aws","amazon web services","ec2","s3","aws lambda","rds"]'::jsonb, 'Cloud computing services offered by Amazon.'),
  ('Machine Learning', 'machine-learning', 'http://data.europa.eu/esco/skill/machine-learning', 'domain', 'ai_ml', '["machine learning","ml","supervised learning","unsupervised learning","predictive modeling"]'::jsonb, 'Statistical and algorithmic modeling from empirical data.'),
  ('Natural Language Processing (NLP)', 'nlp', 'http://data.europa.eu/esco/skill/nlp', 'domain', 'ai_ml', '["nlp","natural language processing","text mining","named entity recognition","ner","text classification"]'::jsonb, 'Computational techniques for analyzing, extracting, and generating human language.'),
  ('scikit-learn', 'scikit-learn', 'http://data.europa.eu/esco/skill/scikit-learn', 'tool', 'ai_ml', '["scikit-learn","sklearn","tf-idf","tfidf"]'::jsonb, 'Python library for classical ML algorithms, feature extraction, and evaluation.'),
  ('spaCy', 'spacy', 'http://data.europa.eu/esco/skill/spacy', 'tool', 'ai_ml', '["spacy","spacy nlp"]'::jsonb, 'Industrial-strength Python NLP library for tokenization, POS tagging, and NER.'),
  ('Hugging Face Transformers', 'huggingface', 'http://data.europa.eu/esco/skill/huggingface', 'tool', 'ai_ml', '["hugging face","huggingface","sentence transformers","sentence-transformers","bert","embeddings"]'::jsonb, 'Pretrained transformer models and sentence embeddings.'),
  ('REST APIs', 'rest-apis', 'http://data.europa.eu/esco/skill/rest-api', 'technical', 'architecture', '["rest","rest api","rest apis","restful","restful api","openapi","swagger"]'::jsonb, 'Designing and consuming HTTP-based representational state transfer APIs.'),
  ('Automated Testing & QA', 'automated-testing', 'http://data.europa.eu/esco/skill/software-testing', 'domain', 'quality', '["pytest","jest","playwright","cypress","unit testing","integration testing","tdd","qa","software testing"]'::jsonb, 'Writing automated unit, integration, and end-to-end verification suites.'),
  ('Communication', 'communication', 'http://data.europa.eu/esco/skill/communication', 'soft', 'interpersonal', '["communication","written communication","verbal communication","technical writing","documentation","presentations"]'::jsonb, 'Conveying technical and business ideas clearly across stakeholders.'),
  ('Problem Solving', 'problem-solving', 'http://data.europa.eu/esco/skill/problem-solving', 'soft', 'cognitive', '["problem solving","problem-solving","critical thinking","analytical thinking","debugging","troubleshooting"]'::jsonb, 'Investigating root causes and formulating structured solutions.'),
  ('Teamwork & Collaboration', 'teamwork', 'http://data.europa.eu/esco/skill/teamwork', 'soft', 'interpersonal', '["teamwork","collaboration","cross-functional collaboration","team player","pair programming","code review"]'::jsonb, 'Working constructively with peers across engineering and product teams.'),
  ('Leadership & Ownership', 'leadership', 'http://data.europa.eu/esco/skill/leadership', 'soft', 'management', '["leadership","mentoring","mentorship","ownership","project management","team lead"]'::jsonb, 'Guiding initiatives, mentoring teammates, and driving delivery accountability.')
on conflict (slug) do update set
  canonical_name = excluded.canonical_name,
  esco_uri = excluded.esco_uri,
  category = excluded.category,
  subcategory = excluded.subcategory,
  aliases = excluded.aliases,
  description = excluded.description;
