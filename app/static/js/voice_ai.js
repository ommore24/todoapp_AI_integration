
document.addEventListener("DOMContentLoaded", function () {

    // ELEMENTS
    const startButton = document.getElementById("startRecording");
    const stopButton = document.getElementById("stopRecording");

    const transcriptBox = document.getElementById("aiTranscript");
    const transcriptContainer = document.getElementById("transcriptContainer");

    const recordingStatus = document.getElementById("recordingStatus");

    const toggleVoiceAI = document.getElementById("toggleVoiceAI");
    const voiceAIContent = document.getElementById("voiceAIContent");

    const extractButton = document.getElementById("extractTask");
    const confirmButton = document.getElementById("confirmAiTask");

    const providerSelect = document.getElementById("aiProvider");

    const loadingMessage = document.getElementById("aiLoading");
    const resultContainer = document.getElementById("aiResult");

    const taskTitle = document.getElementById("aiTaskTitle");
    const taskDescription = document.getElementById("aiTaskDescription");
    const taskPriority = document.getElementById("aiTaskPriority");
    const taskDueDate = document.getElementById("aiTaskDueDate");

    const comparisonMessage = document.getElementById("aiComparison");

    // COLLAPSIBLE ASSISTANT
    toggleVoiceAI?.addEventListener("click", function () {

        const isHidden = voiceAIContent.classList.toggle("hidden");

        toggleVoiceAI.textContent = isHidden
            ? "🎙 Open Assistant"
            : "✕ Close Assistant";

    });

    // SPEECH RECOGNITION SUPPORT
    const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;

    let recognition = null;
    let isRecording = false;
    let finalTranscript = "";

    if (SpeechRecognition) {

        recognition = new SpeechRecognition();

        recognition.lang = "en-IN";
        recognition.continuous = true;
        recognition.interimResults = true;

        // START RECORDING
        startButton.addEventListener("click", function () {

            if (isRecording) return;

            finalTranscript = "";
            transcriptBox.value = "";

            resultContainer.classList.add("hidden");
            transcriptContainer.classList.remove("hidden");

            recordingStatus.textContent = "Starting microphone...";

            try {
                recognition.start();
            } catch (error) {
                recordingStatus.textContent =
                    "Could not start recording. Please try again.";
            }

        });

        // STOP RECORDING
        stopButton.addEventListener("click", function () {

            if (isRecording) {
                recognition.stop();
            }

        });

        // SPEECH RESULT
        recognition.onresult = function (event) {

            let interimTranscript = "";

            for (let i = event.resultIndex; i < event.results.length; i++) {

                const transcript = event.results[i][0].transcript;

                if (event.results[i].isFinal) {
                    finalTranscript += transcript + " ";
                } else {
                    interimTranscript += transcript;
                }

            }

            transcriptBox.value =
                finalTranscript + interimTranscript;

        };

        // RECORDING STARTED
        recognition.onstart = function () {

            isRecording = true;

            startButton.disabled = true;
            stopButton.disabled = false;

            recordingStatus.textContent =
                "🎙 Listening... Speak now.";

        };

        // RECORDING ENDED
        recognition.onend = function () {

            isRecording = false;

            startButton.disabled = false;
            stopButton.disabled = true;

            recordingStatus.textContent =
                transcriptBox.value.trim()
                    ? "Recording completed. Review your transcript."
                    : "No speech detected. Please try again.";

        };

        // ERROR HANDLING
        recognition.onerror = function (event) {
            console.error("Speech recognition error:", event.error, event.message);

            isRecording = false;

            startButton.disabled = false;
            stopButton.disabled = true;

            const messages = {
                "not-allowed": "Microphone permission was denied.",
                "no-speech": "No speech detected. Please try again.",
                "audio-capture": "No microphone was detected.",
                "network": "A network error occurred.",
                "aborted": "Recording was stopped."
            };

            recordingStatus.textContent =
                messages[event.error] ||
                "Speech recognition error: " + event.error;

        };

    } else {

        recordingStatus.textContent =
            "Speech recognition is not supported. Please use Google Chrome.";

        startButton.disabled = true;
    }

    // AI EXTRACTION
    extractButton.addEventListener("click", async function () {

        const transcript = transcriptBox.value.trim();
        const provider = providerSelect.value;

        if (!transcript) {
            recordingStatus.textContent =
                "Please record or enter a task description first.";
            return;
        }

        extractButton.disabled = true;
        loadingMessage.classList.remove("hidden");
        resultContainer.classList.add("hidden");

        recordingStatus.textContent =
            `Sending your task to ${provider === "gemini" ? "Gemini" : "Groq"}...`;

        const startTime = performance.now();

        try {

            const response = await fetch("/api/ai/extract-task", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    transcript: transcript,
                    provider: provider
                })

            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "AI extraction failed.");
            }

            const measuredTime =
                (performance.now() - startTime) / 1000;

            const task = data.task;

            // FILL TASK PREVIEW
            taskTitle.value = task.title || "";
            taskDescription.value = task.description || "";
            taskPriority.value = task.priority || "medium";
            taskDueDate.value = task.due_date || "";

            // DISPLAY RESPONSE TIME
            const apiTime = Number(data.latency_seconds);

            comparisonMessage.textContent =
                `${provider.toUpperCase()} response time: ` +
                `${Number.isFinite(apiTime) ? apiTime.toFixed(2) : measuredTime.toFixed(2)} seconds`;

            loadingMessage.classList.add("hidden");
            resultContainer.classList.remove("hidden");

            recordingStatus.textContent =
                "Task extracted successfully. Review the details before confirming.";

        } catch (error) {

            loadingMessage.classList.add("hidden");

            recordingStatus.textContent =
                error.message || "Something went wrong during AI extraction.";

        } finally {

            extractButton.disabled = false;

        }

    });

    // CONFIRM AND CREATE TASK
    confirmButton.addEventListener("click", async function () {

        const title = taskTitle.value.trim();

        if (!title) {
            recordingStatus.textContent =
                "Task title cannot be empty.";
            return;
        }

        confirmButton.disabled = true;

        try {

            const response = await fetch("/api/tasks", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    title: title,

                    description:
                        taskDescription.value.trim() || null,

                    priority: taskPriority.value,

                    due_date:
                        taskDueDate.value || null

                })

            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Could not create task.");
            }

            // SHOW SUCCESS MESSAGE AFTER RELOAD
            sessionStorage.setItem(
                "taskflow-toast",
                "AI-generated task created successfully."
            );

            location.reload();

        } catch (error) {

            recordingStatus.textContent =
                error.message || "Could not create task.";

            confirmButton.disabled = false;

        }

    });

});
