<script>
    function speak(text) {
        const synth = window.speechSynthesis;
        const utter = new SpeechSynthesisUtterance(text);
        utter.lang = 'en-US';
        synth.speak(utter);
    }

    // Load code and explanation
    function loadExplanation() {
        const topic = document.getElementById("topic").value;
        fetch('/get_explanation', {
            method: 'POST',
            body: new URLSearchParams({ topic })
        })
        .then(res => res.json())
        .then(data => {
            document.getElementById("code").value = data.code;
            document.getElementById("explanation").innerText = "📖 " + data.explanation;
            speak(data.explanation);
        });
    }

    // Execute Python code and show output
    document.addEventListener("DOMContentLoaded", () => {
        document.getElementById("codeForm").addEventListener("submit", function (e) {
            e.preventDefault();
            const formData = new FormData(this);
            fetch("/run_code", {
                method: "POST",
                body: formData
            })
            .then(res => res.json())
            .then(data => {
                document.getElementById("output").innerText = "🖥️ " + data.output;
            })
            .catch(error => {
                document.getElementById("output").innerText = "❌ Error: " + error;
            });
        });
    });
</script>
