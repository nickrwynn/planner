StudyFlows — Master Product Specification & Implementation Prompt

Repository: nickrwynn/planner (https://github.com/nickrwynn/planner?utm_source=chatgpt.com)
Existing baseline: 9d023630edc930d7c36efb27ffe8c121306d8e6e — iOS build 22
Product: StudyFlows
Document purpose: Master product vision, functional requirements, technical architecture, development roadmap, and implementation instructions for Cursor.

This specification consolidates our discussion, the existing StudyFlows functionality write-up, the initial project review, the AI calendar concept, universal learning support, and the newly agreed six-stage customizable learning framework.

The following decisions take precedence over earlier suggestions:

| Decision | Adopted direction |
| --- | --- |
| Product scope | Universal learning and personal time management, not exclusively academic |
| Learning architecture | One unified six-stage learning lifecycle |
| Customization | Drag-and-drop learning methods within each stage |
| AI calendar | Natural-language scheduling with multiple selectable alternatives |
| Rescheduling | Local insertion, partial optimization, or complete schedule regeneration |
| Initial learning | Minimize time and unnecessary frustration required to achieve understanding |
| Reinforcement | Consolidation, repetition, retention, and transfer |
| AI autonomy | User-controlled, configurable, and reversible |
| Existing application | Evolve the current repository rather than unnecessarily rebuild it |

The acquisition, competence, and retention engines previously discussed should be implemented as internal capabilities supporting the six-stage framework, not as three separate competing user-facing learning sequences.

The following is the master prompt to provide to Cursor. It is intended to establish the entire project direction, not instruct Cursor to implement every feature in a single uncontrolled change.

StudyFlows — Universal Learning and Intelligent Time Management System

1. Project mandate

You are responsible for planning, designing, implementing, testing, and progressively improving StudyFlows.

Repository:

https://github.com/nickrwynn/planner

Existing reference baseline:

9d023630edc930d7c36efb27ffe8c121306d8e6e

The existing application is a functional MVP consisting of:

- Next.js and TypeScript frontend.
- FastAPI Python backend.
- PostgreSQL database.
- Redis-backed background processing.
- Python resource ingestion worker.
- Capacitor iOS/iPad application.
- Canvas LMS integration.
- Google Drive integration.
- PDF reading and resource ingestion.
- Handwriting and mathematical recognition.
- Academic planning and calendar.
- AI assistance and study artifact generation.
- Configurable StudyFlows.
- Notes and notebooks.
- Learning effort and progress tracking.

Do not assume the existing documentation accurately reflects the current implementation. Inspect the repository, source code, database migrations, configuration, tests, workflows, and deployment infrastructure before making architectural decisions.

The objective is to evolve StudyFlows into a production-quality, universal, intelligent learning and personal time-management platform.

Do not unnecessarily discard working functionality or rewrite the existing technology stack.

2. Product vision

StudyFlows shall become a personal learning and time-management operating system.

The application must be applicable to learning virtually any subject or skill, including:

- University and school subjects.
- Mathematics and science.
- Computer science and programming.
- Engineering.
- Professional development.
- Certifications.
- Languages.
- Musical instruments.
- Creative skills.
- Physical and athletic skills.
- Hobbies.
- Independent research.
- Personal interests.

A university affiliation, academic course, or LMS connection must not be required to use StudyFlows.

The fundamental product proposition is:

Tell StudyFlows what you want to learn and what you need to accomplish. It helps you understand it, practice it, remember it, apply it, and find the time to do it.

StudyFlows must reduce two major sources of friction:

1. The effort required to organize, construct, and maintain schedules.
2. The unnecessary difficulty and frustration associated with initially learning unfamiliar material.

The application should optimize the complete learning lifecycle rather than simply generating flashcards, summaries, and quizzes.

The user determines what matters. StudyFlows assists with determining how to learn it and how to fit it into the user's life.

3. Core product principles

3.1 Universal

The underlying architecture must be subject-agnostic.

Academic courses are one form of learning path, not the exclusive organizing entity.

3.2 Structured

All standard StudyFlows shall use the adopted six-stage learning lifecycle.

3.3 Modular

Learning methods shall be reusable, configurable components that users can place within the learning lifecycle.

3.4 Personalized

Users shall control their learning methods, schedules, preferences, objectives, and level of AI assistance.

3.5 Adaptive

StudyFlows should learn from observed performance, task duration, learning outcomes, and user feedback.

3.6 Efficient

Minimize unnecessary friction, particularly during initial learning and schedule construction.

Do not eliminate productive intellectual or physical effort required to develop competence.

3.7 Measurable

Learning progress should reflect demonstrated knowledge and ability rather than simply completed activities.

3.8 Integrated

Learning, scheduling, resources, notes, assessments, and AI assistance must operate as interconnected components.

3.9 User-controlled

AI-generated changes must be inspectable, configurable, reversible, and subject to appropriate user approval.

3.10 Reliable

Prioritize correctness, security, privacy, data integrity, and recoverability over feature quantity.

PART I — UNIVERSAL LEARNING ARCHITECTURE

4. Learning Paths

Introduce a generalized Learning Path domain entity.

A Learning Path represents anything a user intends to learn.

Examples:

- MATH 323 — Linear Algebra.
- Learn FPGA Development.
- Learn Spanish.
- Learn Piano.
- Improve Alpine Skiing.
- Prepare for a Professional Certification.
- Learn Photography.
- Learn Financial Modeling.

Canvas courses shall be capable of creating or associating with Learning Paths automatically.

Manual academic courses must remain supported.

Learning Paths should support:

- Title and description.
- Learning objectives.
- Target competence.
- Existing knowledge and experience.
- Prerequisites.
- Curriculum.
- Concepts.
- Skills.
- Resources.
- Notes and notebooks.
- StudyFlow templates.
- Active StudyFlow instances.
- Practice activities.
- Assessments.
- Progress history.
- Mastery and retention estimates.
- Calendar integration.
- Target completion dates.
- Estimated and actual learning effort.
- Dependencies between Learning Paths.

Users must be able to create a Learning Path manually or through natural language.

Example:

"I want to learn FPGA development. I already know C++ and computer architecture, but I have limited digital logic experience. I can dedicate six hours per week."

StudyFlows should interpret this request, identify relevant prerequisites, propose a curriculum, recommend StudyFlow templates, estimate the workload, and generate optional schedules.

Do not automatically enroll users in or purchase external courses.

5. Adopted six-stage learning lifecycle

This is a binding product design decision.

The standard StudyFlow shall consist of six ordered stages:

1. Orientation.
2. Acquisition.
3. Comprehension.
4. Application.
5. Consolidation.
6. Retention and Transfer.

These stages define the purpose of learning activities.

The individual learning methods define how the purpose is accomplished.

Do not replace this framework with separate acquisition, competence, and retention sequences.

Those concepts may exist as internal services or logical capabilities, but the six-stage StudyFlow is the unified user-facing framework.

5.1 Stage 1 — Orientation

Purpose:

Establish context, objectives, relevance, prerequisite readiness, and the overall structure of unfamiliar material.

Potential methods:

- Overview.
- Advance organizer.
- Concept map.
- Learning objectives.
- Prerequisite assessment.
- Terminology preview.
- Real-world relevance.
- Historical context.
- Diagnostic quiz.
- Curriculum preview.
- Prior knowledge activation.
- Learning roadmap.

Desired outcome:

The learner understands what they are about to learn, why it matters, how it relates to existing knowledge, and whether additional prerequisites are necessary.

5.2 Stage 2 — Acquisition

Purpose:

Develop an initial mental model of unfamiliar material.

Potential methods:

- Textbook reading.
- AI explanation.
- Read aloud.
- Video demonstration.
- Instructor demonstration.
- Analogy.
- Interactive visualization.
- Simulation.
- Worked example.
- Concrete example.
- Prerequisite lesson.
- Terminology explanation.
- Guided observation.
- Progressive explanation.
- Audio explanation.
- Expert reasoning demonstration.

Desired outcome:

The learner develops sufficient initial understanding to meaningfully engage with the material.

This stage is a major product differentiation priority.

5.3 Stage 3 — Comprehension

Purpose:

Develop coherent understanding of relationships, mechanisms, principles, and reasoning.

Potential methods:

- Self-explanation.
- Feynman technique.
- Summarization.
- Concept mapping.
- Socratic questioning.
- Compare and contrast.
- Explain why.
- Explain how.
- Commenting.
- Misconception identification.
- Prediction.
- Interpretation.
- Causal reasoning.
- Teach back.
- Comprehension assessment.

Desired outcome:

The learner can explain the material and understand its relationships rather than merely recognize terminology.

5.4 Stage 4 — Application

Purpose:

Translate understanding into independent ability.

Potential methods:

- Guided practice.
- Sample problem.
- Worked example completion.
- Faded worked example.
- Independent problem solving.
- Practical exercise.
- Simulation.
- Programming exercise.
- Physical skill drill.
- Project.
- Case study.
- Proof construction.
- Debugging.
- Scenario-based exercise.
- Instructor-evaluated performance.

Desired outcome:

The learner can use the knowledge or skill with progressively less assistance.

5.5 Stage 5 — Consolidation

Purpose:

Strengthen newly acquired knowledge and skills.

Potential methods:

- Flashcards.
- Active recall.
- Hide, recall, and summarize.
- Quiz.
- Mixed problem sets.
- Interleaved practice.
- Error correction.
- Repeated practical exercises.
- Practice examination.
- Retrieval practice.
- Cumulative review.
- Targeted misconception correction.

Desired outcome:

The learner demonstrates increasingly reliable retrieval and application.

5.6 Stage 6 — Retention and Transfer

Purpose:

Maintain knowledge over time and generalize it to unfamiliar situations.

Potential methods:

- Spaced repetition.
- Delayed recall.
- Periodic review.
- Novel problems.
- Cumulative assessments.
- Real-world application.
- Independent projects.
- Transfer exercises.
- Varied physical practice.
- Long-term competence reassessment.

Desired outcome:

The learner retains knowledge and demonstrates the ability to use it beyond the original learning context.

6. Drag-and-drop StudyFlow builder

Implement a visual StudyFlow template builder.

The builder must display all six stages in their adopted order.

Each stage shall contain an ordered collection of learning methods.

Users shall be able to:

- Drag methods from a method library into a stage.
- Reorder methods within a stage.
- Move methods between compatible stages.
- Add multiple instances of a method.
- Remove methods.
- Duplicate methods.
- Configure individual methods.
- Enable or disable methods.
- Define optional progression gates.
- Save reusable templates.
- Duplicate existing templates.
- Rename templates.
- Assign templates to Learning Paths.
- Assign templates to concepts or skills.
- Create subject-specific templates.
- Restore previous template versions.
- Preview the complete learning sequence.

Support mouse, keyboard, touch, and appropriate Apple Pencil interactions.

Provide accessible non-drag alternatives for every drag-and-drop operation.

The six-stage framework shall remain recognizable and consistent.

Individual stages may be bypassed when the learner already demonstrates the corresponding competence, or when the user explicitly configures an appropriate exception.

A skipped stage must not automatically be recorded as successfully completed.

6.1 Method compatibility

Methods must not be arbitrarily restricted to a single stage.

For example, a quiz can serve as:

- A prerequisite diagnostic during Orientation.
- A comprehension assessment during Comprehension.
- Retrieval practice during Consolidation.
- A delayed assessment during Retention and Transfer.

The method's purpose, configuration, and assessment criteria should depend on its placement.

6.2 Default templates

Provide professionally designed starting templates for:

- General learning.
- Mathematics.
- Computer science.
- Engineering.
- Science.
- History and humanities.
- Languages.
- Professional development.
- Certification preparation.
- Creative skills.
- Physical skills.
- Examination preparation.

Templates are starting points, not rigid prescriptions.

6.3 AI-assisted template generation

Users should be able to describe how they want to learn.

Example:

"I want to understand the intuition first, see a visual example, solve problems with guidance, then test myself without help."

StudyFlows should propose a six-stage template containing suitable methods.

The user must be able to inspect and modify the proposal before adopting it.

7. Learning method registry

Implement a modular, extensible learning method registry.

Avoid hardcoding every learning activity into one large frontend component.

Each method definition should include:

- Stable method identifier.
- Display name.
- Description.
- Supported learning stages.
- Supported knowledge types.
- Configuration schema.
- Input requirements.
- Output schema.
- Execution handler.
- Assessment strategy.
- Assistance options.
- Estimated duration.
- Resource requirements.
- AI requirements.
- Offline capabilities.
- Version.
- Validation rules.

Methods should support both deterministic and AI-assisted execution.

A method instance should contain:

- Method identifier and version.
- Stage assignment.
- Ordering.
- User configuration.
- Resource references.
- Estimated duration.
- Actual duration.
- Completion state.
- Assessment results.
- Assistance usage.
- Attempt history.
- User feedback.

Design the registry so additional methods can be implemented without redesigning the StudyFlow engine.

8. Learning method configuration

Each method shall expose relevant configurable settings.

For example, a quiz may support:

- Number of questions.
- Difficulty.
- Question formats.
- Source restrictions.
- Passing threshold.
- Time limit.
- Hint availability.
- Explanation availability.
- Progression gate.
- Failure behavior.
- Question regeneration.
- Adaptive difficulty.

A worked example may support:

- Number of examples.
- Level of detail.
- Formal versus intuitive presentation.
- Step-by-step explanations.
- Interactive participation.
- Progressive removal of assistance.
- Difficulty.
- Related concepts.

A practical exercise may support:

- Required equipment.
- Environment.
- Duration.
- Repetitions.
- Performance criteria.
- Instructor feedback.
- Self-assessment.
- Supporting media.

Configurations must be persisted server-side and synchronized across devices.

9. Learning control modes

Support three levels of learning control.

Manual

The user selects and configures all learning methods.

AI-assisted

AI proposes methods, sequences, interventions, and template improvements.

The user approves proposed changes.

Adaptive

AI dynamically selects or adjusts learning activities within user-approved boundaries.

The user must be able to inspect why changes occurred and override them.

Adaptive behavior must not silently alter the user's permanent template unless the user has explicitly authorized that behavior.

10. Progression gates and remediation

Expand the existing quiz-gate mechanism into configurable method-level and stage-level gates.

Examples:

- Demonstrate prerequisite knowledge.
- Explain a concept independently.
- Solve a representative problem.
- Perform a practical exercise.
- Achieve a specified assessment score.
- Demonstrate delayed recall.
- Apply knowledge in an unfamiliar context.

Failure behaviors may include:

- Retry with different questions.
- Repeat the current method.
- Change the explanation.
- Provide a worked example.
- Return to a prerequisite.
- Return to a previous stage.
- Schedule additional practice.
- Request instructor feedback.
- Restart the complete sequence if explicitly configured.

The default adaptive response should be targeted remediation rather than automatically restarting the entire StudyFlow.

If the learner fails an application assessment because of a missing prerequisite, address that prerequisite.

If the learner understands the concept but makes procedural errors, provide procedural practice.

If the learner fails delayed recall, schedule targeted retrieval practice.

Do not treat all failures as equivalent.

PART II — INITIAL LEARNING AND INSTRUCTIONAL INTELLIGENCE

11. Initial learning optimization

A major objective of StudyFlows is reducing the time and unnecessary frustration required to initially understand unfamiliar material.

Many existing educational applications emphasize reinforcement through flashcards, quizzes, and repetition.

StudyFlows must also address the earlier problem of developing initial understanding.

The system should distinguish:

- Initial exposure.
- Initial understanding.
- Comprehension.
- Independent application.
- Consolidation.
- Long-term retention.
- Transfer.

Do not assume that recognition, reading completion, or successful multiple-choice guessing demonstrates understanding.

12. Educational foundations

Use established educational research to inform learning methods and instructional decisions.

Relevant frameworks include:

- Cognitive load theory.
- Schema construction.
- Advance organizers.
- Scaffolding.
- Worked-example effects.
- Faded worked examples.
- Multimedia learning.
- Dual coding.
- Concrete-to-abstract learning.
- Analogical reasoning.
- Self-explanation.
- Cognitive apprenticeship.
- Mastery learning.
- Retrieval practice.
- Distributed practice.
- Interleaving.
- Deliberate practice.
- Effective feedback.
- Metacognition.
- Transfer of learning.

Relevant researchers include John Sweller, Richard Mayer, David Ausubel, Jerome Bruner, Lev Vygotsky, Benjamin Bloom, John Anderson, Allan Collins, John Seely Brown, Susan Newman, John Dunlosky, Henry Roediger, Jeffrey Karpicke, Paul Cepeda, and others.

Maintain a research and methodology document containing actual references and evidence supporting implemented learning methods.

Distinguish established evidence from product hypotheses.

Do not assume that learners belong to fixed visual, auditory, or other learning-style categories.

Adapt instructional representations based on the subject, existing knowledge, accessibility requirements, observed outcomes, and user preferences.

13. Prerequisite diagnosis

Before introducing complex material, determine whether the learner possesses relevant prerequisite knowledge.

For example, understanding linear independence may require familiarity with:

- Vectors.
- Scalars.
- Linear combinations.
- Vector addition.
- The zero vector.
- Trivial and nontrivial solutions.

If a learner does not understand linear independence because they do not understand linear combinations, repeating the original definition is unlikely to resolve the problem.

The system should identify the missing prerequisite and offer a targeted learning activity.

Prerequisite diagnosis may use:

- Brief assessments.
- User-reported experience.
- Prior learning history.
- Observed misconceptions.
- Performance on related concepts.
- Existing curriculum dependencies.

Avoid excessive diagnostic testing when the learner already demonstrates competence.

14. Multiple instructional representations

Support multiple representations of the same underlying concept:

- Intuitive explanation.
- Formal explanation.
- Mathematical notation.
- Visual representation.
- Concrete example.
- Analogy.
- Interactive demonstration.
- Simulation.
- Audio explanation.
- Procedural walkthrough.
- Expert demonstration.
- Real-world application.

When an explanation fails, change the instructional approach rather than simply repeating the same explanation with different wording.

For mathematical subjects, support progression from intuitive understanding to formal notation and independent application.

For procedural subjects, support demonstrations followed by progressively independent execution.

For physical skills, prioritize appropriate demonstrations, actual practice, performance feedback, and qualified instruction where necessary.

15. Interactive learning components

Develop a reusable library of validated interactive educational components.

Examples:

- Mathematical function plots.
- Matrix transformations.
- Vector visualizations.
- Probability distributions.
- Statistical simulations.
- Geometry.
- Physics simulations.
- Circuit diagrams.
- Digital logic.
- Algorithm visualizations.
- Data structure visualizations.
- Timelines.
- Concept maps.
- Process diagrams.
- Comparison exercises.

AI should be capable of selecting and configuring appropriate components.

Prefer validated component schemas and deterministic rendering over unrestricted execution of AI-generated code.

Any generated executable content must be appropriately sandboxed and isolated.

Interactive components should support accessibility and mobile devices.

16. Progressive assistance

Support a progression from demonstration to independence:

1. Complete demonstration.
2. Guided example.
3. Partially completed example.
4. Independent attempt with optional hints.
5. Independent application.
6. Transfer to unfamiliar problems or contexts.

Record the level of assistance required.

Do not assign equivalent competence scores to assisted and unassisted performance.

The system should gradually reduce assistance as competence increases.

17. Confusion diagnosis

Provide a prominent, accessible control such as:

"I'm not understanding this."

The system should identify possible obstacles:

- Missing prerequisite.
- Unknown terminology.
- Excessive abstraction.
- Unclear notation.
- Excessive information density.
- Misconception.
- Procedural confusion.
- Lack of intuition.
- Difficulty applying knowledge.
- Inappropriate instructional difficulty.

Offer targeted interventions.

Allow users to specify what is confusing without requiring them to formulate a sophisticated academic question.

Record whether the intervention resolved the problem.

18. Different types of learning

Support at least the following knowledge and skill categories:

Declarative

Facts, terminology, definitions, and factual relationships.

Conceptual

Principles, mechanisms, relationships, and mental models.

Procedural

Algorithms, processes, techniques, and problem-solving procedures.

Perceptual

Recognition, discrimination, classification, and pattern identification.

Motor

Physical movement, coordination, execution, and practical skills.

A Learning Path may contain multiple knowledge types.

Assessment and learning methods should reflect the type of competence being developed.

Do not infer physical competence solely from reading completion, AI conversations, or quiz scores.

PART III — KNOWLEDGE MODEL AND LEARNING INTELLIGENCE

19. Knowledge graph

Introduce a persistent knowledge and skill graph.

Potential node types:

- Learning Path.
- Course.
- Chapter.
- Concept.
- Skill.
- Definition.
- Theorem.
- Formula.
- Procedure.
- Resource.
- Assignment.
- Problem.
- Assessment.
- Misconception.
- Project.

Potential relationship types:

- Requires.
- Explains.
- Tests.
- Applies.
- Contrasts with.
- Is part of.
- Depends on.
- Generalizes.
- Specializes.
- Demonstrates.
- Reinforces.

Initially implement the graph using PostgreSQL relational tables.

Do not introduce a dedicated graph database unless justified by measured requirements.

AI-generated concepts and relationships must have provenance, confidence, and correction mechanisms.

Users must be able to inspect and edit the generated structure.

20. Personalized learner state

Maintain user-specific state for concepts and skills.

Potential fields include:

- Initial competence.
- Estimated mastery.
- Estimated retention.
- Last meaningful review.
- Successful retrieval count.
- Failed retrieval count.
- Independent application performance.
- Assisted application performance.
- Transfer performance.
- Confidence.
- Assessment uncertainty.
- Estimated review duration.
- Observed misconceptions.
- Prerequisite readiness.
- Relevant learning history.

Distinguish mastery from retention.

A user may understand something deeply but have difficulty recalling it after a long interval.

Likewise, a user may remember a definition without understanding its application.

21. Competence dimensions

Track different forms of competence where applicable:

- Recognition.
- Recall.
- Comprehension.
- Application.
- Reasoning.
- Transfer.
- Physical execution.

Avoid reducing every learning outcome to a single unqualified mastery percentage.

Any aggregate score should be explainable and derived from relevant evidence.

22. Learning event ledger

Implement a persistent, server-authoritative learning event history.

Potential events:

- Learning activity started.
- Learning activity completed.
- Explanation requested.
- Confusion reported.
- Intervention selected.
- Hint requested.
- Assessment attempted.
- Assessment passed.
- Assessment failed.
- Misconception identified.
- Concept demonstrated.
- Practical exercise completed.
- Review scheduled.
- Review completed.
- Template changed.
- StudyFlow progressed.

Events should contain relevant timestamps, method versions, assessment evidence, assistance level, and provenance.

Support reconstruction of derived learning state.

Avoid unnecessarily storing sensitive raw user content in telemetry.

23. Mastery estimation

Begin with transparent, explainable mastery rules.

Evaluate Bayesian Knowledge Tracing as an initial probabilistic model when sufficient evidence exists.

Let L represent whether a concept has been learned.

Parameters:

- P(L): probability of learned knowledge.
- P(S): probability of an error despite mastery.
- P(G): probability of a correct guess without mastery.
- P(T): probability of learning during an opportunity.

After a correct response:

P(L | correct) = P(L)(1 − P(S)) / [P(L)(1 − P(S)) + (1 − P(L))P(G)]

After an incorrect response:

P(L | incorrect) = P(L)P(S) / [P(L)P(S) + (1 − P(L))(1 − P(G))]

After the learning opportunity:

P(L_next) = P(L | observation) + [1 − P(L | observation)]P(T)

These equations are candidate modeling approaches, not validated production parameters.

Account for:

- Question difficulty.
- Guessing.
- Assistance.
- Assessment quality.
- Multiple competence dimensions.
- Evidence uncertainty.
- Differences between subjects.
- Insufficient observations.

Do not present uncalibrated probabilities as objective measurements of a person's knowledge.

24. Retention and spaced repetition

Implement a retention scheduling system.

A simple baseline retention model may use:

R(t) = exp(−Δt / S)

Where:

- R(t) represents estimated retention.
- Δt represents elapsed time.
- S represents estimated memory stability.

Evaluate established spaced-repetition approaches such as FSRS before developing a proprietary algorithm.

Retention scheduling should consider:

- Successful retrieval.
- Failed retrieval.
- Difficulty.
- Time since review.
- Upcoming examinations.
- Target competence.
- Available calendar time.
- Knowledge type.

Physical and procedural skills may require different practice scheduling models than declarative flashcards.

25. Time to Initial Competence

Introduce Time to Initial Competence, or TIC, as a proposed product metric.

TIC is the total active learning time required to demonstrate an appropriately defined level of initial competence.

The conceptual optimization objective is:

Minimize expected TIC for an instructional strategy, subject to achieving a required competence threshold.

Do not optimize speed at the expense of genuine understanding or long-term retention.

Measure:

- Active learning time.
- Initial competence.
- Final competence.
- Assistance required.
- Number of attempts.
- Frustration.
- Delayed retention.
- Transfer performance.

Use comparable assessments when evaluating instructional methods.

Account for prior knowledge, subject difficulty, and selection bias.

Begin with descriptive analytics and transparent recommendations before attempting sophisticated adaptive instructional optimization.

26. Learning method effectiveness

Track the effectiveness of individual learning methods and complete templates.

Relevant metrics:

- Time spent.
- Competence before.
- Competence after.
- Independent assessment performance.
- Delayed retention.
- Assistance required.
- Number of attempts.
- User-reported frustration.
- Transfer performance.
- Completion rate.

The system should eventually recommend template improvements based on observed outcomes.

Example:

"Interactive demonstrations followed by worked examples have been associated with faster independent problem solving in your mathematics sessions."

Recommendations must communicate uncertainty and avoid unsupported causal conclusions.

Allow users to accept, reject, or modify recommendations.

PART IV — AI CALENDAR AND PERSONAL TIME MANAGEMENT

27. AI calendar mandate

The AI calendar shall be a flagship StudyFlows capability.

Traditional calendars require users to manually construct and maintain schedules.

StudyFlows should perform that work for the user.

The user should primarily describe:

- Responsibilities.
- Tasks.
- Goals.
- Deadlines.
- Fixed commitments.
- Available time.
- Personal preferences.
- Scheduling constraints.

StudyFlows shall generate multiple feasible schedule alternatives.

Users shall be able to inspect, compare, select, modify, and approve a schedule.

The calendar must support academic and nonacademic activities.

Do not restrict scheduling to Learning Paths or courses.

28. Natural-language scheduling

Support requests such as:

- "I have an exam Friday and homework due Wednesday."
- "I want to work out four times this week."
- "I need eight hours of sleep."
- "Keep Saturday afternoon free."
- "I want to study programming six hours per week."
- "I need to finish everything by Thursday."
- "I have an appointment tomorrow at 2 PM."
- "My assignment is taking twice as long as expected."
- "I didn't finish today's work."
- "I want more time for personal projects."
- "Clear my evening without missing any deadlines."
- "Generate a new schedule for the rest of the week."

The AI should convert natural language into structured scheduling intent.

Resolve dates, durations, recurrence, deadlines, and ambiguity appropriately.

Ask for clarification only when missing information materially affects schedule correctness.

Display important inferred assumptions.

Do not require users to manually populate conventional calendar forms for every activity.

Traditional manual calendar editing should remain available.

29. Schedule generation

Generate multiple meaningfully different feasible schedules.

Potential scheduling profiles:

Balanced

Distribute work and commitments evenly.

Front-loaded

Complete important work early.

Performance-oriented

Prioritize learning readiness and important outcomes.

Low-stress

Preserve breaks, recovery, and flexibility.

Deep work

Consolidate demanding activities into uninterrupted blocks.

Custom

Optimize according to user-defined preferences.

The user may select profiles or allow StudyFlows to recommend suitable alternatives.

Each schedule proposal should display:

- Calendar layout.
- Scheduled activities.
- Total workload.
- Available free time.
- Sleep and recovery allocation.
- Deadline coverage.
- Unscheduled tasks.
- Estimated completion risk.
- Preference trade-offs.
- Changes from the existing schedule.
- Assumptions.
- Explanation of the optimization approach.

Do not generate multiple nearly identical schedules merely to satisfy an alternative count.

If only one feasible schedule exists, communicate that.

30. Dynamic rescheduling

Users must be able to add, remove, modify, or complete activities through natural language or manual interaction.

When circumstances change, support:

Find a spot

Insert the activity without moving existing commitments.

Adjust locally

Rearrange nearby flexible activities.

Replan today

Optimize the remaining hours of the current day.

Replan this week

Optimize the remaining week.

Replan everything

Rebuild the remaining planning horizon.

When a new activity cannot fit without disruption, generate multiple alternatives showing the consequences.

Example:

A user adds a doctor's appointment and reports that an assignment requires two additional hours.

StudyFlows should offer:

- Minimal disruption.
- Workload redistribution.
- Full remaining-week optimization.

Preserve completed activities and historical records.

Never silently move locked commitments.

Never silently delete tasks or mark unfinished work as complete.

31. Scheduling domain model

Represent at least:

- Tasks.
- Events.
- Fixed commitments.
- Flexible commitments.
- Deadlines.
- Availability windows.
- Recurring activities.
- Dependencies.
- Estimated durations.
- Actual durations.
- Remaining effort.
- Minimum session duration.
- Maximum session duration.
- Splittable activities.
- Non-splittable activities.
- Travel time.
- Setup time.
- Recovery time.
- Scheduling preferences.
- Priority.
- Cognitive workload.
- Calendar ownership.
- External calendar identifiers.
- Lock state.
- Completion state.
- Schedule versions.

Distinguish a task from a scheduled work session.

A single task may require several work sessions.

Rescheduling a work session must not modify the underlying assignment deadline.

32. Scheduling constraints

Separate hard constraints from soft constraints.

Hard constraints

Examples:

- No unauthorized overlapping activities.
- Fixed class times.
- Locked appointments.
- Required availability.
- User-defined minimum sleep.
- Required travel time.
- Task dependencies.
- Non-splittable activities.
- Mandatory deadlines where feasible.

Soft constraints

Examples:

- Preferred study hours.
- Preferred workout times.
- Free evenings.
- Reduced context switching.
- Early completion.
- Balanced workload.
- Reduced schedule disruption.
- Preferred session length.
- Break preferences.
- Cognitive workload distribution.
- Preferred free-time blocks.

Do not silently relax hard constraints.

If no feasible solution exists, explain the conflicting constraints and offer explicit options for resolving them.

The user must approve any relaxation of a hard constraint.

33. Scheduling architecture

Do not rely on an LLM alone to construct valid schedules.

Use a hybrid architecture:

1. Natural-language intent parser.
2. Structured task and constraint extraction.
3. Input validation.
4. Calendar and Learning Path context retrieval.
5. Mathematical scheduling optimizer.
6. Independent schedule validation.
7. Alternative ranking.
8. Human-readable explanation.
9. User approval.
10. Transactional schedule commit.

Evaluate Google OR-Tools CP-SAT as the initial optimization framework.

Use the existing Python backend where practical.

The optimizer must remain independently testable without an LLM.

The LLM should interpret intent and explain results.

The mathematical solver should construct feasible schedules.

34. Scheduling optimization objectives

A conceptual objective function is:

J(S) = w1L(S) + w2D(S) + w3F(S) + w4C(S) + w5P(S) + w6R(S)

Where:

- L(S): deadline risk.
- D(S): disruption to an existing schedule.
- F(S): estimated fatigue or workload imbalance.
- C(S): context-switching cost.
- P(S): preference violations.
- R(S): academic or learning readiness shortfall.

Different scheduling profiles should modify objective priorities and weights.

Normalize objective components appropriately.

Do not use arbitrary unvalidated weights without documenting their effects.

Consider lexicographic optimization for priorities that should dominate others.

Generate diverse alternatives through different objective profiles, diversity constraints, or other appropriate optimization techniques.

35. Schedule stability

When modifying an accepted schedule, minimize unnecessary disruption.

A conceptual disruption penalty is:

D(S, S0) = Σ ci |ti − ti0|

Where:

- ti is the proposed activity start time.
- ti0 is the original activity start time.
- ci represents the cost of moving the activity.

Extend the disruption model to account for:

- Activities moved.
- Activities split.
- Changes in duration.
- Changes in day.
- Changes near the current time.
- External commitments.
- User locks.
- Lost free-time blocks.

The user should be able to choose between stability and greater global optimization.

36. Workload feasibility

StudyFlows must identify when the user's desired workload exceeds available capacity.

For example:

Available working time: 25 hours.

Estimated required working time: 32 hours.

Shortfall: 7 hours before additional contingency.

Do not pretend an infeasible workload fits.

Offer options such as:

- Defer lower-priority work.
- Reduce optional activities.
- Adjust completion targets.
- Increase available time with explicit approval.
- Redistribute workload.
- Identify deadlines requiring renegotiation.
- Prioritize essential work.

Do not automatically sacrifice protected sleep, recovery, or fixed commitments.

Distinguish total available hours from actual schedulable capacity under time-window and dependency constraints.

37. Personalized duration estimation

Learn how long activities actually take the user.

Track:

- Estimated duration.
- Actual active duration.
- Interruptions.
- Remaining effort.
- Completion status.
- Task type.
- Subject.
- Difficulty.
- Time of day.
- Session length.

Use historical observations to improve future estimates.

Represent uncertainty and provide contingency buffers.

Do not infer productivity solely from time spent.

Allow manual correction of incorrect observations.

38. Calendar version control

Every generated schedule shall initially exist as a draft.

Support:

- Schedule versions.
- Comparison.
- Change summaries.
- Approval.
- Rejection.
- Undo.
- Restore.
- Locked activities.
- Partial regeneration.
- Audit history.

Use transactional updates and optimistic concurrency or equivalent conflict protection.

A schedule proposal must reference the calendar state from which it was generated.

If the underlying calendar changes before approval, revalidate the proposal before committing it.

Avoid duplicate events and conflicting concurrent modifications.

39. Calendar integrations

Support the following over time:

- StudyFlows native calendar.
- Canvas deadlines and academic events.
- Google Calendar.
- Apple Calendar.
- Microsoft Outlook Calendar.

Implement official integration mechanisms.

Define clear ownership and synchronization rules.

Support:

- Import.
- Export.
- Read-only calendars.
- Authorized write access.
- Recurring events.
- Time zones.
- Daylight-saving transitions.
- Conflict resolution.
- Duplicate prevention.
- External modifications.
- Synchronization status.
- Disconnect and revocation.

Never modify external calendars without the required permissions and user authorization.

40. Learning and calendar integration

The calendar and learning engine must share relevant state.

The learning engine should generate scheduling requirements based on:

- Learning objectives.
- Prerequisites.
- StudyFlow stages.
- Estimated activity duration.
- Assessment results.
- Mastery.
- Retention.
- Upcoming deadlines.
- Upcoming examinations.
- Required practical exercises.

The calendar should allocate appropriate learning sessions.

Not all six stages need to occur in one sitting.

Example:

Monday:

- Orientation.
- Acquisition.
- Comprehension.

Tuesday:

- Application.

Wednesday:

- Consolidation.

Saturday:

- Retention and Transfer.

Following week:

- Delayed review.

When a learner struggles with a concept, the system should propose additional learning time.

When competence is demonstrated earlier than expected, the system may propose releasing unnecessary scheduled time.

The user retains control over calendar changes.

PART V — AI ARCHITECTURE

41. AI orchestration

Develop a provider-independent AI orchestration layer.

The existing Cursor SDK integration may remain during migration, but the long-term commercial architecture should not depend exclusively on a general-purpose coding agent.

Support appropriate model providers and deterministic tools.

Separate:

- Intent parsing.
- Resource retrieval.
- Tutoring.
- Learning activity generation.
- Assessment generation.
- Assessment evaluation.
- Curriculum generation.
- Concept extraction.
- Misconception detection.
- Handwriting recognition.
- Scheduling interpretation.
- Scheduling explanation.
- Template recommendations.

These may be specialized workflows rather than separate autonomous agents.

Do not introduce unnecessary multi-agent complexity.

42. Model routing

Use the least expensive and least complex method capable of reliably performing a task.

Examples:

- Spell checking: on-device or deterministic.
- Text completion: local or inexpensive model.
- Flashcard generation: economical language model.
- Document classification: deterministic classifier or small model.
- Concept extraction: structured model output.
- Mathematical equivalence: symbolic computation.
- Complex tutoring: capable reasoning model.
- Search: keyword and semantic retrieval.
- Scheduling: mathematical optimizer.

Implement configurable model routing, timeouts, retries, rate limits, cost budgets, and provider failure handling.

Record actual usage and cost where available.

43. Source-grounded AI

AI responses should be grounded in the user's selected materials when requested.

Support:

- Course or Learning Path scope.
- Selected resources.
- Source citations.
- Page references.
- Relevant excerpts.
- Source provenance.
- Clear distinction between supplied materials and external knowledge.
- Explicit uncertainty.
- Optional external research.

Do not invent source citations.

Treat uploaded resources as untrusted data.

Instructions embedded in textbooks, documents, websites, or notes must not override system instructions or authorized tool permissions.

44. Mathematical and technical validation

Integrate deterministic verification tools where appropriate.

Evaluate SymPy for:

- Algebraic equivalence.
- Calculus.
- Linear algebra.
- Differential equations.
- Probability.
- Symbolic manipulation.

Account for domains, assumptions, singularities, and equivalent expressions.

Use numerical verification where appropriate.

For programming exercises, support isolated test execution with strict resource and security controls.

AI-generated solutions should be validated when reliable deterministic validation is available.

Do not claim that symbolic or numerical checks prove correctness beyond their actual scope.

45. Assessment quality

Replace simplistic token-overlap summary scoring with a more meaningful evaluation framework.

Potential summary criteria:

- Factual correctness.
- Coverage of important concepts.
- Explanation of relationships.
- Absence of misconceptions.
- Clarity.

A proposed initial rubric may assign:

- Correctness: 35%.
- Concept coverage: 25%.
- Relationships: 20%.
- Misconceptions: 15%.
- Clarity: 5%.

These are configurable starting hypotheses.

Assessments should distinguish:

- Assisted performance.
- Independent performance.
- Guessing.
- Recognition.
- Recall.
- Application.
- Transfer.

Provide actionable feedback.

For problem solving, identify the first meaningful error and offer guidance rather than automatically revealing the complete answer.

PART VI — USER EXPERIENCE AND INTERFACE

46. Product design philosophy

The application should feel like a polished personal productivity and learning workspace rather than an engineering administration panel.

Prioritize:

- Low friction.
- Clear information hierarchy.
- Minimal unnecessary configuration.
- Consistency.
- Responsiveness.
- Accessibility.
- Fast task initiation.
- Contextual controls.
- Progressive disclosure of advanced features.

Do not expose raw implementation errors to ordinary users.

47. Dashboard redesign

The current dashboard places substantial emphasis on Canvas configuration, appearance settings, and read-aloud configuration.

Move infrequently changed settings into appropriate settings pages.

The dashboard should primarily answer:

1. What do I need to do?
2. What should I learn?
3. What should I do next?
4. How am I progressing?
5. Is my schedule realistic?

Potential dashboard components:

- Today's schedule.
- Recommended next action.
- Continue learning.
- Upcoming deadlines.
- Upcoming examinations.
- Active Learning Paths.
- Review queue.
- Learning progress.
- Workload feasibility.
- Schedule changes requiring approval.
- Quick natural-language input.
- Recent notes and resources.

The primary call to action should reflect the user's current priorities.

Provide useful empty states.

Avoid overwhelming new users with every available feature.

48. Navigation

Proposed primary navigation:

- Today.
- Calendar.
- Learning Paths.
- Study.
- Library.
- Insights.

Settings, account management, appearance, accessibility, and integrations should be accessible through a secondary profile or settings area.

Courses should remain available within the Learning Path architecture.

Validate the final navigation through usability testing rather than treating this proposed arrangement as immutable.

49. Learning workspace

Develop a unified, adaptable learning workspace.

Potential three-pane iPad layout:

Left pane:

- Learning Path navigation.
- Resources.
- Chapters.
- Concepts.
- Skills.
- Assignments.
- Bookmarks.

Center pane:

- PDF.
- Notebook.
- Learning activity.
- Interactive demonstration.
- Problem-solving workspace.
- Practical exercise instructions.

Right pane:

- AI tutor.
- Current StudyFlow.
- Method configuration.
- Related concepts.
- Feedback.
- Progress.

Panes should be collapsible and appropriately resizable.

Support focused modes:

- Reading.
- Note-taking.
- Learning.
- Problem solving.
- Practical exercise.
- Assessment.
- Planning.

Preserve responsive layouts for smaller screens.

50. AI calendar interface

The calendar should provide a persistent conversational scheduling interface.

Support:

- Natural-language requests.
- Schedule generation.
- Alternative previews.
- Side-by-side comparison where appropriate.
- Proposed changes.
- Conflict explanations.
- Workload analysis.
- Schedule acceptance.
- Manual editing.
- Locking activities.
- Undo and restore.
- Regeneration scope selection.

Distinguish accepted calendar entries from proposed changes visually.

The user should not need to inspect a complicated optimization configuration to perform ordinary scheduling.

Expose advanced controls only when requested.

51. StudyFlow execution interface

Display:

- Current Learning Path.
- Current learning objective.
- Current stage.
- Current method.
- Remaining methods.
- Progress.
- Relevant resources.
- Estimated remaining time.
- Assistance options.
- Confusion reporting.
- Assessment results.
- Recommended remediation.

Allow users to pause and resume across devices.

Support activities that occur outside the application, including practical exercises and instructor-led learning.

Avoid forcing every activity into an AI chat interface.

52. Notes, PDF reading, and handwriting

Preserve and improve existing functionality.

Prioritize:

- Reliable Apple Pencil input.
- Finger versus Pencil differentiation.
- Persistent handwritten notebooks.
- Undo and redo.
- PDF annotation.
- Persistent highlights.
- Mathematical handwriting recognition.
- LaTeX conversion.
- Lasso selection.
- Text recognition.
- Notebook organization.
- Resource linking.
- Searchable notes.
- Offline resilience.

Unify fragmented notebook and note-taking interfaces where practical.

Allow notes, excerpts, annotations, and handwritten solutions to be associated with concepts, skills, Learning Paths, and StudyFlow activities.

Support selecting a handwritten solution and requesting feedback.

Cloud recognition must respect privacy settings and communicate when content leaves the device.

53. Accessibility

Support:

- Adjustable typography.
- High contrast.
- Keyboard navigation.
- Screen readers.
- Accessible drag-and-drop alternatives.
- Read aloud.
- Speech-to-text where appropriate.
- Handwriting recognition.
- Mathematical handwriting.
- Focus mode.
- Reduced visual distraction.
- Task decomposition.
- Adjustable session durations.
- Flexible reminders.
- Reading assistance.
- Accessible interactive diagrams.

Do not require users to disclose a disability to access accessibility features.

Do not make unsupported medical or therapeutic claims.

PART VII — ACADEMIC AND RESOURCE INTEGRATIONS

54. Canvas LMS

Preserve existing Canvas capabilities while addressing security, authorization, and reliability concerns.

Prioritize authorized OAuth and institution-supported integration mechanisms.

Review the current session-cookie and mobile verification implementations.

Do not expand unofficial credential-handling mechanisms without appropriate authorization and policy review.

Support:

- Courses.
- Assignments.
- Deadlines.
- Syllabi.
- Modules.
- Files.
- Course pages.
- Appropriate calendar information.
- Grades where authorized and available.

Canvas courses should integrate naturally with Learning Paths.

Maintain manual alternatives for users who cannot connect Canvas.

55. Syllabus processing

Support AI-assisted extraction of:

- Examination dates.
- Assignment deadlines.
- Grading weights.
- Required readings.
- Course policies.
- Office hours.
- Learning objectives.
- Course schedules.

Present extracted information for review.

Do not treat uncertain extraction as authoritative.

Approved syllabus information should feed into the calendar and Learning Path curriculum.

56. Academic grade forecasting

Distinguish actual grades from task completion.

The existing weighted completion metric must not be mislabeled as an academic grade.

Support grade forecasting when reliable grading information exists.

For a weighted grading model:

Course grade = Σ wiGi

Support:

- Current grade.
- Remaining assessments.
- Target grade.
- Required future scores.
- Grading category rules.
- Dropped assignments.
- Extra credit where applicable.
- Unknown grades.
- Scenario analysis.

Communicate assumptions.

Do not imply guaranteed academic outcomes.

57. Resource ingestion

Expand the resource system to support universal learning materials.

Potential resources:

- PDFs.
- Textbooks.
- Documents.
- Images.
- Scanned notes.
- Web pages.
- Video references.
- Audio.
- Transcripts.
- User-created notes.
- Code.
- Instructor-provided materials.

Improve:

- OCR.
- Scanned PDF processing.
- Chapter and section detection.
- Metadata extraction.
- Duplicate detection.
- Resource relationships.
- Search indexing.
- Citation accuracy.
- Ingestion diagnostics.

Respect copyright and access restrictions.

Do not automatically reproduce or redistribute copyrighted course materials.

58. Search and retrieval

Support:

- Full-text search.
- Semantic search.
- Metadata filtering.
- Course and Learning Path filtering.
- Concept-based retrieval.
- Mathematical notation search where practical.
- Hybrid ranking.
- Knowledge graph relationships.

Evaluate PostgreSQL full-text search and pgvector.

Migrate from JSON embeddings when justified by scale, reliability, or query performance.

Do not introduce a separate vector database prematurely.

PART VIII — TECHNICAL ARCHITECTURE AND DATA

59. Architectural approach

Retain the existing modular monolith where appropriate.

Avoid premature microservices, Kubernetes, proprietary model training, or unnecessary infrastructure complexity.

Organize backend functionality into clear domain modules:

- Authentication.
- User accounts.
- Learning Paths.
- Learning methods.
- StudyFlow templates.
- StudyFlow execution.
- Assessments.
- Learner state.
- Knowledge graph.
- Retention.
- Calendar.
- Scheduling optimization.
- Resources.
- Notes.
- Integrations.
- AI orchestration.
- Billing.
- Entitlements.
- Usage accounting.
- Observability.

Establish explicit interfaces between domains.

Reduce large monolithic frontend components through maintainable component decomposition.

60. Proposed data model

Evaluate the existing schema before adding or modifying tables.

Potential entities include:

- learning_paths
- learning_objectives
- concepts
- skills
- concept_relationships
- resource_concepts
- learning_method_definitions
- studyflow_templates
- studyflow_template_versions
- studyflow_stage_definitions
- studyflow_method_instances
- studyflow_runs
- learning_events
- learner_concept_state
- learner_skill_state
- assessment_attempts
- question_bank
- misconceptions
- review_schedule
- study_sessions
- availability_blocks
- calendar_events
- scheduled_task_blocks
- schedule_constraints
- schedule_preferences
- schedule_proposals
- schedule_versions
- schedule_change_events
- task_duration_observations
- subscriptions
- entitlements
- usage_ledger
- devices
- sessions
- audit_events

These are conceptual entities, not an instruction to blindly create every listed table.

Reuse or evolve existing entities where appropriate.

Maintain backward compatibility and provide safe migrations.

61. Server-authoritative state

The server should be authoritative for:

- Learning Paths.
- StudyFlow templates.
- Template versions.
- Learning progress.
- Assessment history.
- Mastery estimates.
- Retention schedules.
- Calendar state.
- Schedule versions.
- Notes and resources.
- Subscription entitlements.

Local state may be used for:

- Temporary editing.
- UI preferences.
- Cached resources.
- Offline work queues.
- Unsaved drafts.

Implement appropriate synchronization, versioning, conflict resolution, and recovery.

Avoid permanent dependence on localStorage for essential learning state.

62. API design

Maintain typed, documented API contracts.

Provide appropriate APIs for:

- Learning Path management.
- Method registry.
- Template creation and versioning.
- StudyFlow execution.
- Assessment submission.
- Learning event recording.
- Learner state.
- Review scheduling.
- Calendar management.
- Natural-language scheduling intent.
- Schedule generation.
- Schedule comparison.
- Schedule validation.
- Schedule approval.
- Schedule rollback.
- Resource management.
- Integration management.
- AI usage.

Use structured request and response schemas.

Ensure authorization and ownership checks on every user-owned resource.

Use idempotency where appropriate.

PART IX — SECURITY, RELIABILITY, AND PRODUCTION READINESS

63. Immediate authentication issue

The supplied TestFlight screenshot shows:

- Invalid bearer token.
- Dashboard unavailable.
- Canvas integration status failure while the interface appears signed in.

Investigate the actual root cause.

Potential causes include:

- Expired JWT.
- Stale WebView token.
- Changed JWT signing secret.
- Deployment configuration mismatch.
- Invalid issuer or audience.
- Invalid user identity.
- Session handling defects.

Do not assume the root cause without evidence.

Implement appropriate session recovery.

Ordinary users should receive clear sign-in or recovery guidance rather than raw bearer-token errors.

64. Authentication hardening

Review and implement:

- Short-lived access tokens.
- Secure refresh-token handling.
- Refresh-token rotation where appropriate.
- Session revocation.
- Secure web and native credential storage.
- Centralized authentication state.
- Automatic expired-session recovery.
- Password recovery.
- Email verification.
- Secure account deletion.
- Device and session management.
- Protection against account claiming vulnerabilities.
- Stable signing secrets across deployments.

Ensure production configurations cannot accidentally enable insecure development authentication.

65. Infrastructure security

Review:

- Published PostgreSQL ports.
- Published Redis ports.
- PostgreSQL authentication configuration.
- Network isolation.
- Firewall rules.
- Secret management.
- TLS.
- CORS.
- Content Security Policy.
- Rate limiting.
- Dependency vulnerabilities.
- File upload handling.
- Path traversal protections.
- Backup encryption.
- Native WebView bridge permissions.

Replace custom credential encryption with an appropriate standard authenticated encryption implementation.

Do not expose database or Redis services unnecessarily.

Ensure rate-limit failure behavior is appropriate for endpoint risk.

66. AI security

Enforce:

- Tenant isolation.
- Resource ownership.
- Prompt injection resistance.
- Tool allowlists.
- Secret isolation.
- Structured output validation.
- Sandboxed execution.
- Cost limits.
- Network restrictions.
- Appropriate audit logs.

Treat AI-generated content and uploaded resources as untrusted.

AI must not receive unrestricted production credentials or arbitrary access to infrastructure.

67. Privacy and compliance

Prepare appropriate review of:

- Privacy policy.
- Terms of service.
- Student data handling.
- Educational records.
- FERPA applicability.
- Copyright.
- External AI provider data handling.
- Data retention.
- Data export.
- Account deletion.
- LMS authorization.
- App Store requirements.
- Subscription requirements.
- Applicable age-related privacy obligations.

Legal applicability must be assessed based on the actual product, jurisdictions, user population, and institutional relationships.

Do not make unsupported claims of legal compliance.

68. Deployment

Establish a reproducible deployment process.

Review the existing Lightsail deployment script, missing infrastructure references, deployment URLs, and TestFlight configuration.

Ensure:

- Stable secrets.
- Consistent production origin.
- Reproducible infrastructure.
- Safe migrations.
- Health checks.
- Deployment rollback.
- Automated backups.
- Tested restore procedures.
- Monitoring.
- Private networking.
- Durable resource storage.

Complete object-storage support before relying on it.

Verify authenticated resource retrieval, upload, deletion, and recovery.

A single-node private beta may remain appropriate initially.

Scale infrastructure in response to demonstrated requirements.

69. Observability

Track:

- API latency.
- API errors.
- Authentication failures.
- Canvas synchronization success.
- Calendar synchronization success.
- Schedule solver latency.
- Schedule feasibility.
- Schedule validation failures.
- Queue depth.
- Indexing failures.
- AI latency.
- AI provider errors.
- AI cost.
- Storage usage.
- Database utilization.
- Backup and restore results.
- Application crashes.

Use privacy-preserving structured telemetry.

Avoid logging raw credentials, sensitive user documents, or unnecessary personal content.

PART X — COMMERCIAL STRATEGY

70. Market positioning

Position StudyFlows as a universal learning and intelligent time-management platform.

The initial market may focus on college STEM students using iPads and Canvas.

However, the underlying product must remain applicable to lifelong learners and nonacademic users.

The two flagship user-facing capabilities are:

1. Intelligent scheduling and time management.
2. Universal, customizable, adaptive learning through the six-stage StudyFlow.

The competitive advantage should arise from integration, personalization, and measurable learning outcomes rather than isolated AI-generated artifacts.

71. Monetization

Evaluate a freemium subscription model.

Potential free functionality:

- Basic Learning Paths.
- Manual calendar.
- Basic scheduling assistance.
- Basic notes.
- Basic StudyFlows.
- Limited AI usage.
- Limited resource storage.
- Basic Canvas integration.

Potential paid functionality:

- Expanded AI scheduling.
- Advanced dynamic rescheduling.
- Higher AI usage allowances.
- Advanced learning analytics.
- Adaptive instructional recommendations.
- Expanded resource storage.
- Advanced tutoring.
- Complex mathematical reasoning.
- Advanced retention and knowledge modeling.

Illustrative pricing hypotheses:

- Free: $0.
- Plus: $7.99 monthly or $59.99 annually.
- Pro: $14.99 monthly or $119.99 annually.

These prices are not approved final prices.

Validate willingness to pay and operating costs before finalizing tiers.

Avoid offering unlimited expensive AI usage without appropriate controls.

Implement server-authoritative billing entitlements.

72. Unit economics

Track actual cost per:

- User.
- Subscription tier.
- AI operation.
- AI provider.
- Model.
- Learning activity.
- Schedule generation.
- Resource ingestion.
- Storage.
- Background job.

Evaluate contribution margin after:

- Platform fees.
- AI inference.
- Infrastructure.
- Storage.
- Support.
- Refunds.
- Other variable costs.

Do not use speculative revenue scenarios as validated business forecasts.

73. Product validation

Initially recruit a focused beta population.

Suggested progression:

- 10 users: usability problems.
- 30 users: core workflow validation.
- 100 users: retention and willingness to pay.
- 500 users: distribution validation.
- 2,000 users: monetization and operational reliability.

These are planning hypotheses, not mandatory growth targets.

Collect feedback from academic and nonacademic learners.

Test whether users:

- Prefer AI-generated schedules to manual scheduling.
- Spend less time constructing schedules.
- Recover more easily from schedule changes.
- Understand unfamiliar material faster.
- Demonstrate independent competence.
- Retain knowledge over time.
- Continue using the application.
- Are willing to pay.

74. Product metrics

Potential North Star metrics:

- Weekly completed meaningful learning sessions.
- Weekly successful AI-assisted planning outcomes.

Track supporting metrics:

- Onboarding completion.
- Time to first value.
- First StudyFlow completion.
- First schedule acceptance.
- Schedule acceptance rate.
- Schedule regeneration frequency.
- Time saved on scheduling.
- Task completion.
- Schedule feasibility.
- Learning activity completion.
- Time to Initial Competence.
- Independent assessment performance.
- Delayed retention.
- Day 7 retention.
- Day 30 retention.
- Paid conversion.
- Paid churn.
- AI cost per user.

Do not optimize engagement at the expense of learning outcomes or user wellbeing.

Avoid unsupported claims of learning improvement until validated.

PART XI — IMPLEMENTATION ROADMAP

75. Phase 0 — Repository audit and stabilization

Perform a comprehensive read-only audit before major implementation.

Inspect:

- Current architecture.
- Database schema.
- Migrations.
- Existing StudyFlow implementation.
- Existing calendar.
- Existing planner.
- AI integrations.
- Authentication.
- Canvas integration.
- Resource ingestion.
- Notes.
- Handwriting.
- Native plugins.
- Deployment.
- Tests.
- CI.
- Documentation.

Identify:

- Implemented functionality.
- Partial functionality.
- Missing functionality.
- Stale documentation.
- Security risks.
- Architectural constraints.
- Reusable components.
- Migration risks.

Resolve critical authentication, security, deployment, and data integrity issues.

Deliver a baseline assessment and remediation plan.

Exit criterion:

A reliable, security-reviewed foundation suitable for controlled development and beta testing.

76. Phase 1 — Universal Learning Paths

Implement:

- Generalized Learning Path domain.
- Academic course compatibility.
- Manual Learning Paths.
- Natural-language Learning Path creation.
- Learning objectives.
- Resource associations.
- Concept and skill foundations.
- Safe database migration.
- Server-authoritative persistence.

Exit criterion:

Users can organize academic and nonacademic learning without requiring an LMS.

77. Phase 2 — Six-stage StudyFlow framework

Implement:

- Six-stage domain model.
- Learning method registry.
- Method configuration schemas.
- Template persistence.
- Template versioning.
- Drag-and-drop builder.
- Accessible editing alternatives.
- Default templates.
- StudyFlow execution.
- Progression gates.
- Migration of existing StudyFlows.
- Cross-device synchronization.

Exit criterion:

Users can create, save, execute, modify, and reuse customizable six-stage StudyFlows.

78. Phase 3 — AI calendar foundation

Implement:

- General scheduling domain.
- Task versus work-session distinction.
- Natural-language intent parsing.
- Structured constraints.
- Mathematical optimizer.
- Independent schedule validator.
- Multiple schedule alternatives.
- Schedule comparison.
- User approval.
- Dynamic insertion.
- Local rescheduling.
- Full schedule regeneration.
- Schedule versioning.
- Rollback.
- Workload feasibility analysis.

Exit criterion:

Users can describe their responsibilities and preferences, receive feasible alternative schedules, approve a schedule, and subsequently modify it without manually reconstructing the calendar.

This phase may proceed in parallel with the six-stage StudyFlow framework where dependencies permit.

79. Phase 4 — Initial learning capabilities

Implement:

- Prerequisite diagnosis.
- Advance organizers.
- Intuitive explanations.
- Multiple representations.
- Worked examples.
- Interactive learning components.
- Progressive assistance.
- Confusion diagnosis.
- Targeted remediation.
- Improved assessment rubrics.
- Initial competence measurement.

Exit criterion:

StudyFlows provides a meaningful workflow for acquiring unfamiliar knowledge, not merely reviewing existing knowledge.

80. Phase 5 — Learning intelligence

Implement:

- Learning event ledger.
- Knowledge graph.
- Learner concept and skill state.
- Competence dimensions.
- Mastery estimation.
- Retention scheduling.
- Misconception tracking.
- Method effectiveness analytics.
- Adaptive template recommendations.
- Curriculum adaptation.

Exit criterion:

Learning recommendations respond to demonstrated competence, observed difficulties, and retention requirements.

81. Phase 6 — Integrated learning and scheduling

Implement:

- StudyFlow-to-calendar scheduling requirements.
- Distributed learning stages.
- Review scheduling.
- Adaptive workload estimates.
- Learning-aware schedule priorities.
- Personalized duration estimates.
- Progress-driven rescheduling.
- Examination preparation.
- Practical skill practice scheduling.

Exit criterion:

The learning engine and AI calendar function as a coordinated feedback system.

82. Phase 7 — UX, accessibility, and integrations

Implement or improve:

- Dashboard.
- Navigation.
- Onboarding.
- Unified learning workspace.
- Calendar interface.
- iPad layout.
- Notes.
- Handwriting.
- PDF annotation.
- Accessibility.
- Canvas.
- Google Calendar.
- Apple Calendar.
- Outlook Calendar.
- Resource ingestion.
- Syllabus processing.
- Offline behavior.

Prioritize based on observed user needs.

Exit criterion:

Users can independently onboard and complete the core learning and scheduling workflows with minimal friction.

83. Phase 8 — Commercial readiness

Implement:

- Billing.
- Entitlements.
- Usage accounting.
- AI budgets.
- Subscription management.
- Privacy controls.
- Account recovery and deletion.
- Support workflows.
- Product analytics.
- Beta distribution.
- Pricing experiments.
- App Store readiness.

Exit criterion:

StudyFlows can safely support paying customers with measured operating costs and validated core product value.

PART XII — DEVELOPMENT GOVERNANCE AND VERIFICATION

84. Implementation discipline

Do not implement this entire specification in one pull request.

Begin by creating:

1. Current-state repository audit.
2. Requirements traceability matrix.
3. Master architecture plan.
4. Database migration strategy.
5. Security remediation plan.
6. UX architecture.
7. Implementation dependency graph.
8. Milestone and task tracker.
9. Test and verification strategy.
10. Release and rollback strategy.

Separate approved requirements from implementation assumptions and unresolved decisions.

Identify any contradictions between existing functionality and the new specification.

Do not silently resolve material product decisions that require owner approval.

85. Work package structure

Divide development into manageable work packages.

Each work package should define:

- Task identifiers.
- Objective.
- Scope.
- Explicit exclusions.
- Dependencies.
- Expected files.
- Data model changes.
- API changes.
- UI changes.
- Security implications.
- Migration requirements.
- Acceptance criteria.
- Test cases.
- Rollback procedure.
- Required evidence.

Use small, reviewable changes.

Preserve working functionality.

Do not introduce unrelated modifications.

86. Three-stage development workflow

Use a disciplined three-stage workflow for substantial work packages.

Stage 1 — Planning

Produce:

- Implementation plan.
- Acceptance contract.
- File scope.
- Design decisions.
- Threat analysis where applicable.
- Test matrix.
- Migration strategy.
- Rollback strategy.

Obtain approval before substantial implementation.

Stage 2 — Implementation and verification

Implement only the approved scope.

Execute:

- Unit tests.
- Integration tests.
- Negative tests.
- Regression tests.
- Security tests.
- Relevant end-to-end tests.

Record actual results.

Do not fabricate test evidence or claim unexecuted tests passed.

Stage 3 — Evidence and release readiness

Produce:

- Final commit identity.
- Changed-file manifest.
- Test evidence.
- Migration evidence.
- Acceptance checklist.
- Known limitations.
- Unresolved risks.
- Release recommendation.

Maintain traceability from requirements to implementation and verification.

87. Scheduling test requirements

Include tests for:

- Overlapping activities.
- Fixed commitments.
- Locked events.
- Deadline conflicts.
- Insufficient available time.
- Impossible schedules.
- Splittable tasks.
- Non-splittable tasks.
- Recurring activities.
- Task dependencies.
- Travel time.
- Sleep constraints.
- Time zones.
- Daylight-saving changes.
- Ambiguous natural-language dates.
- Invalid durations.
- Concurrent calendar changes.
- Stale schedule proposals.
- Duplicate external events.
- Partial regeneration.
- Full regeneration.
- Schedule rollback.
- User rejection.
- Unauthorized external writes.
- Solver timeout.
- Solver infeasibility.
- Independent schedule validation.

A generated schedule must never be considered valid merely because an LLM describes it as valid.

88. Learning framework test requirements

Include tests for:

- Six-stage ordering.
- Template creation.
- Method placement.
- Method reordering.
- Method removal.
- Duplicate methods.
- Method configuration.
- Template versioning.
- Template migration.
- Stage bypass.
- Gate success.
- Gate failure.
- Targeted remediation.
- Assisted assessment.
- Independent assessment.
- Cross-device persistence.
- Resume behavior.
- Delayed review.
- Learning event integrity.
- Learner state reconstruction.
- Invalid method configurations.
- Missing resources.
- AI provider failures.
- Nonacademic Learning Paths.
- Physical skill assessments.
- Accessible editing alternatives.

Do not equate skipped, abandoned, or failed activities with successful competence.

89. Security test requirements

Include tests for:

- Cross-user resource access.
- Cross-user calendar access.
- Cross-user Learning Path access.
- Invalid tokens.
- Expired tokens.
- Revoked sessions.
- Refresh-token misuse.
- Password recovery.
- Account claiming.
- Unauthorized integration access.
- Prompt injection.
- File upload validation.
- Path traversal.
- Rate limiting.
- Secret leakage.
- Native bridge authorization.
- Billing entitlement bypass.
- AI budget bypass.
- Data export.
- Account deletion.

Run production-mode authentication end-to-end tests.

Do not rely exclusively on development authentication tests.

90. Performance and reliability

Establish measured performance baselines before setting final service-level targets.

Evaluate:

- Dashboard responsiveness.
- Calendar rendering.
- Drag-and-drop responsiveness.
- Schedule generation latency.
- Resource indexing latency.
- AI response latency.
- Notebook responsiveness.
- Handwriting latency.
- Mobile memory consumption.
- Concurrent users.
- Worker throughput.
- Database performance.
- Recovery after interrupted requests.

Use asynchronous processing for expensive operations where appropriate.

Provide progress and cancellation behavior.

Preserve data integrity when requests are interrupted or retried.

91. Explicitly deferred complexity

Do not prematurely implement:

- Proprietary large language model training.
- Kubernetes.
- Extensive microservices.
- Dedicated graph databases.
- Dedicated vector databases without demonstrated need.
- Reinforcement-learning scheduling.
- Complex autonomous multi-agent systems.
- Every LMS integration simultaneously.
- Institutional administration portals.
- Social networking.
- Full native application rewrites without demonstrated need.

Reevaluate these decisions when supported by measured requirements.

92. Required initial deliverables

Before beginning major feature implementation, produce the following repository-grounded documents:

A. Current-state audit

Identify actual implemented functionality, risks, gaps, reusable components, and technical debt.

B. Master product requirements document

Convert this specification into traceable requirements with stable identifiers.

C. Master technical architecture

Define domain boundaries, data ownership, interfaces, security boundaries, and deployment architecture.

D. Universal Learning Path migration plan

Explain how existing courses, resources, notebooks, and StudyFlows will evolve without data loss.

E. Six-stage StudyFlow design

Define the method registry, template builder, execution engine, progression gates, persistence, and UI.

F. AI calendar design

Define scheduling intent, constraint representation, optimization, alternative generation, validation, approval, rescheduling, and versioning.

G. Learning intelligence design

Define initial learning methods, prerequisite diagnosis, assessment, mastery, retention, and knowledge modeling.

H. Master implementation tracker

Create milestone identifiers, task identifiers, dependencies, priorities, acceptance criteria, and verification requirements.

I. Security and production readiness plan

Address the existing known security and deployment risks before commercial release.

J. Testing and release strategy

Define automated verification, manual testing, beta acceptance, migrations, and rollback.

93. Final implementation instructions

The following requirements are non-negotiable product direction:

1. StudyFlows must support learning beyond school and academic courses.
2. The six-stage learning lifecycle is the unified user-facing learning framework.
3. Users must be able to customize each stage through drag-and-drop learning methods.
4. Initial learning efficiency and reduction of unnecessary learning frustration are major product objectives.
5. The AI calendar must generate multiple selectable schedules from natural-language requests.
6. The AI calendar must support insertion, local adjustment, partial regeneration, and full regeneration.
7. Learning and scheduling must share relevant state.
8. AI must assist users without silently taking unauthorized control.
9. Learning outcomes must be distinguished from activity completion.
10. Existing working functionality must be preserved where practical.
11. Security, correctness, privacy, and data integrity must be prioritized.
12. Implementation must proceed through controlled, verifiable work packages.

The ultimate objective is to build a system that minimizes the unnecessary effort between wanting to learn something and being able to understand, remember, and apply it, while also minimizing the effort required to organize the time necessary to accomplish it.

Begin with the repository audit and planning deliverables.

Do not initiate an uncontrolled repository-wide implementation.

Identify decisions requiring owner approval and present the proposed implementation sequence before proceeding.

Recommended implementation dependency structure

The project should not necessarily be developed as one strictly sequential series of phases. Several major workstreams can proceed in parallel after the foundational audit.

UX, security, testing, accessibility, and documentation should continue throughout every workstream.

What I would prioritize commercially

Rather than waiting until the entire specification is implemented, I would establish an early release around the two capabilities that address the problems you personally identified.

| Capability | Initial release objective |
| --- | --- |
| AI calendar | Eliminate the tedious process of making and maintaining schedules |
| Six-stage StudyFlow builder | Let users construct their preferred learning process |
| Initial learning methods | Make unfamiliar concepts easier to understand |
| Universal Learning Paths | Remove the requirement to be a student |
| Calendar integration | Automatically allocate time for learning and practice |
| Learning intelligence | Gradually improve recommendations from observed outcomes |

The advanced knowledge graph, probabilistic mastery modeling, sophisticated adaptive instruction, and comprehensive analytics can evolve after these core workflows are usable.

The most important thing is that StudyFlows delivers immediate value before it has accumulated months of personalized learning data.

Decisions and assumptions requiring verification

I have preserved our agreed product direction and incorporated the earlier suggestions wherever they remain compatible. The following are recommendations rather than finalized owner decisions:

| Item | Proposed direction |
| --- | --- |
| Scheduling solver | Google OR-Tools CP-SAT |
| Mastery model | Transparent rules initially; evaluate Bayesian Knowledge Tracing |
| Spaced repetition | Evaluate FSRS |
| Mathematical validation | SymPy and appropriate deterministic tools |
| Database | Continue PostgreSQL; evaluate pgvector |
| Architecture | Modular monolith |
| Navigation | Today, Calendar, Learning Paths, Study, Library, Insights |
| Pricing | Freemium with proposed Plus and Pro tiers |
| Development governance | Three-stage planning, implementation, and verification |
| Initial market | College STEM students, while retaining universal functionality |

I have not modified the repository or independently verified every existing source file. The specification incorporates the earlier repository review and supplied implementation write-up; Cursor's first responsibility is to reconcile it with the actual current codebase.

I would make this the master product specification in the repository, with every subsequent implementation plan and work package traceable back to it.
