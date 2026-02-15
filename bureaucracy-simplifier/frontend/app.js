// DOM elements
const inputTextElement = document.getElementById("documentInput");
const outputDivElement = document.getElementById("output");
const simplifyButton = document.getElementById("simplifyBtn");
const clearButton = document.getElementById("clearBtn");
const consentCheckbox = document.getElementById("consentCheckbox");
const statusDisplay = document.getElementById("status-display");

// Demo mode flag - works without API
const DEMO_MODE = true;
const API_ENDPOINT = "PASTE_YOUR_API_URL_HERE"; // Replace with actual API URL in production

// Sample knowledge base for demo mode
const knowledgeBase = {
    "tax": {
        purpose: "Annual Income Tax Filing",
        eligibility: "All citizens with annual income above ₹2.5 lakhs and all businesses regardless of income",
        required_actions: [
            "Gather all financial documents (PAN card, bank statements, investment proofs)",
            "Collect Form 16 from employer (for salary earners)",
            "Calculate total taxable income",
            "Apply applicable deductions under Section 80C-80U",
            "File return online via incometax.gov.in",
            "Pay any outstanding tax due",
            "Download and save acknowledgment"
        ],
        deadlines: "July 31st for regular taxpayers; October 31st for businesses requiring audit",
        next_steps: "After filing, verify tax calculation and respond to any notices from IT department"
    },
    "passport": {
        purpose: "Passport Renewal",
        eligibility: "Indian citizens with expiring or expired passports",
        required_actions: [
            "Book appointment online at passportindia.gov.in",
            "Fill application form (Re-issue of Passport)",
            "Submit required documents at Passport Seva Kendra (PSK)",
            "Complete biometric enrollment",
            "Pay applicable fees",
            "Track application status online",
            "Collect passport from designated office"
        ],
        deadlines: "Normal: 30 days; Tatkal: 1 week",
        next_steps: "Schedule police verification after document submission"
    },
    "aadhaar": {
        purpose: "Aadhaar Card Services",
        eligibility: "Indian residents who do not have Aadhaar or need updates",
        required_actions: [
            "Book appointment at uidai.gov.in or visit nearest Aadhaar center",
            "Carry proof of identity and address documents",
            "Submit biometric (fingerprint and iris) and photo",
            "Collect enrollment ID",
            "Receive Aadhaar letter within 60-90 days"
        ],
        deadlines: "No deadline - ongoing enrollment",
        next_steps: "Update mobile number and email for online services"
    },
    "driving": {
        purpose: "Driving License Renewal",
        eligibility: "Citizens with valid or expired driving licenses",
        required_actions: [
            "Apply online at parivahan.gov.in",
            "Submit medical certificate (if required)",
            "Pay renewal fees",
            "Book slot for driving test (if expired > 5 years)",
            "Visit RTO for document verification"
        ],
        deadlines: "Valid for 20 years from issue date (or until age 50)",
        next_steps: "Apply for International Driving Permit if planning to drive abroad"
    },
    "default": {
        purpose: "Government Document Processing",
        eligibility: "Indian citizens seeking information about government processes",
        required_actions: [
            "Visit the official government website for the specific service",
            "Read eligibility criteria carefully",
            "Gather required documents",
            "Fill application form completely",
            "Pay applicable fees",
            "Submit application and note acknowledgment number",
            "Track application status online"
        ],
        deadlines: "Varies by service - check official website",
        next_steps: "Follow up through official channels if no response within expected time"
    }
};

// Function to find relevant knowledge base entry
function findRelevantEntry(query) {
    const queryLower = query.toLowerCase();
    
    // Check for keywords
    if (queryLower.includes("tax") || queryLower.includes("income") || queryLower.includes("itr") || queryLower.includes("filing")) {
        return knowledgeBase["tax"];
    }
    if (queryLower.includes("passport") || queryLower.includes("visa")) {
        return knowledgeBase["passport"];
    }
    if (queryLower.includes("aadhaar") || queryLower.includes("uidai")) {
        return knowledgeBase["aadhaar"];
    }
    if (queryLower.includes("driving") || queryLower.includes("license") || queryLower.includes("vehicle") || queryLower.includes("car")) {
        return knowledgeBase["driving"];
    }
    
    return knowledgeBase["default"];
}

// Add event listener for consent checkbox
consentCheckbox.addEventListener('change', function() {
    simplifyButton.disabled = !this.checked;
});

// Add clear button functionality
clearButton.addEventListener('click', function() {
    inputTextElement.value = "";
    outputDivElement.innerHTML = '<p class="placeholder-text">Your simplified document will appear here...</p>';
    outputDivElement.classList.remove('has-content');
    hideStatus();
});

simplifyButton.addEventListener("click", async function () {
    const inputText = inputTextElement.value.trim();
    
    // Clear previous output
    outputDivElement.innerHTML = "";

    if (inputText.length === 0) {
        showStatus("Please paste a government document before clicking simplify.", "error");
        return;
    }

    if (!consentCheckbox.checked) {
        showStatus("Please confirm consent before submitting.", "error");
        return;
    }

    // Show initial status
    showStatus("Processing document... Please wait.", "info");
    
    // Set loading state
    simplifyButton.classList.add('loading');
    simplifyButton.disabled = true;

    try {
        if (DEMO_MODE) {
            // Simulate processing delay
            await new Promise(resolve => setTimeout(resolve, 1500));
            
            // Get relevant knowledge base entry
            const result = findRelevantEntry(inputText);
            
            // Add demo metadata
            result.job_id = "demo_" + Date.now();
            result.explainability = {
                why: `You asked about document containing "${inputText.substring(0, 50)}..."`,
                sources_used: ["Sample Government Documents Database v1.0"],
                knowledge_version: "1.0.0",
                prompt_version: "1.0.0",
                disclaimer: "This information is based on synthetic public dataset v1.0. Always verify with official government sources."
            };
            result.ethics_compliance = {
                follows_guidelines: true,
                no_legal_advice: true,
                verification_required: true
            };
            
            // Display the result
            const formattedOutput = formatResponseWithExplainability(result);
            outputDivElement.innerHTML = formattedOutput;
            outputDivElement.classList.add('has-content');
            
            showStatus("Document processed successfully!", "success");
        } else {
            // Production API call
            const locationHint = "";
            
            const response = await fetch(API_ENDPOINT, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    text: inputText,
                    location: locationHint,
                    consent: consentCheckbox.checked
                })
            });

            if (!response.ok) {
                if (response.status === 400) {
                    const errorData = await response.json();
                    showStatus(`Validation error: ${errorData.message || errorData.error}`, "error");
                    if (errorData.suggestion) {
                        outputDivElement.innerHTML = `<p class="error-suggestion">Suggestion: ${errorData.suggestion}</p>`;
                    }
                    return;
                } else if (response.status === 404) {
                    showStatus("Service not found. Please check the API endpoint.", "error");
                    return;
                } else if (response.status === 500) {
                    showStatus("Server error. Please try again later.", "error");
                    outputDivElement.textContent = "We're experiencing technical difficulties. Please try again later.";
                    return;
                } else {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
            }

            const data = await response.json();
            const formattedOutput = formatResponseWithExplainability(data);
            outputDivElement.innerHTML = formattedOutput;
            outputDivElement.classList.add('has-content');
            
            showStatus("Document processed successfully!", "success");
        }
    } catch (error) {
        if (error.name === 'TypeError' && error.message.includes('fetch')) {
            showStatus("Network error. Please check your connection.", "error");
            outputDivElement.textContent = "Unable to connect to the service. Please check your internet connection and try again.";
        } else {
            showStatus(`Error processing document: ${error.message}`, "error");
            console.error("Error:", error);
        }
    } finally {
        // Remove loading state
        simplifyButton.classList.remove('loading');
        simplifyButton.disabled = !consentCheckbox.checked;
    }
});

// Function to show status message
function showStatus(message, type) {
    statusDisplay.textContent = message;
    statusDisplay.className = 'status-message ' + type;
}

// Function to hide status message
function hideStatus() {
    statusDisplay.className = 'status-message';
    statusDisplay.textContent = '';
}

// Function to format response with explainability
function formatResponseWithExplainability(data) {
    let output = "";
    
    // Check if this is an error response
    if (data.error) {
        output += `<div class="error-box">❌ ERROR: ${data.error}</div>`;
        if (data.message) {
            output += `<p>MESSAGE: ${data.message}</p>`;
        }
        if (data.suggestion) {
            output += `<p class="suggestion">💡 Suggestion: ${data.suggestion}</p>`;
        }
        return output;
    }
    
    // Add trust signals
    output += `<div class="trust-section">`;
    output += `<strong>🔒 Trust Signals</strong><br>`;
    output += `• This information is based on public sample data only<br>`;
    output += `• We do not store your documents after processing<br>`;
    output += `• This tool does not have official government affiliation<br>`;
    output += `• Always verify with official government sources`;
    output += `</div>`;
    
    // Main content
    output += `<div class="section-title">📌 Purpose</div>`;
    output += `<p>${data.purpose || "Not available"}</p>`;
    
    output += `<div class="section-title">👤 Who is Eligible</div>`;
    output += `<p>${data.eligibility || "Not specified"}</p>`;
    
    output += `<div class="section-title">✅ Required Actions</div>`;
    if (Array.isArray(data.required_actions)) {
        data.required_actions.forEach((action, index) => {
            output += `<div class="action-item"><strong>${index + 1}.</strong> ${action}</div>`;
        });
    } else {
        output += `<p>- Not specified</p>`;
    }
    
    output += `<div class="section-title">📅 Deadlines</div>`;
    output += `<p>${data.deadlines || "Not specified"}</p>`;
    
    output += `<div class="section-title">👉 What to Do Next</div>`;
    output += `<p>${data.next_steps || "Not specified"}</p>`;
    
    // Limitations
    if (data.limitations) {
        output += `<div class="warning-box">`;
        output += `<strong>⚠️ Limitations</strong><br>`;
        output += `${data.limitations}`;
        output += `</div>`;
    }
    
    // Warnings if any
    if (Array.isArray(data.warnings) && data.warnings.length > 0) {
        output += `<div class="warning-box">`;
        output += `<strong>⚠️ Warnings</strong><br>`;
        data.warnings.forEach(warning => {
            output += `• ${warning}<br>`;
        });
        output += `</div>`;
    }
    
    // Ethics compliance
    if (data.ethics_compliance) {
        output += `<div class="section-title">🛡️ Ethics Compliance</div>`;
        output += `<p>• Follows Guidelines: ${data.ethics_compliance.follows_guidelines ? '✅' : '❌'}</p>`;
        output += `<p>• No Legal Advice: ${data.ethics_compliance.no_legal_advice ? '✅' : '❌'}</p>`;
        output += `<p>• Verification Required: ${data.ethics_compliance.verification_required ? '✅' : '❌'}</p>`;
    }
    
    // Explainability section
    if (data.explainability) {
        output += `<div class="section-title">🔍 Explainability Information</div>`;
        output += `<p><strong>Why you're seeing this:</strong><br>${data.explainability.why || "Not specified"}</p>`;
        
        output += `<p><strong>Sources used:</strong></p>`;
        if (Array.isArray(data.explainability.sources_used) && data.explainability.sources_used.length > 0) {
            data.explainability.sources_used.forEach(source => {
                output += `<p>• ${source}</p>`;
            });
        } else {
            output += `<p>• No specific sources referenced</p>`;
        }
        
        output += `<p><strong>Knowledge version:</strong> ${data.explainability.knowledge_version || "Unknown"}</p>`;
        output += `<p><strong>Prompt version:</strong> ${data.explainability.prompt_version || "Unknown"}</p>`;
        
        output += `<div class="disclaimer-box">`;
        output += `<strong>📝 Disclaimer:</strong><br>`;
        output += `${data.explainability.disclaimer || "Always verify with official government sources."}`;
        output += `</div>`;
    } else {
        output += `<div class="warning-box">`;
        output += `<strong>⚠️ Important:</strong><br>`;
        output += `This information is based on sample data. Always verify with official government sources.`;
        output += `</div>`;
    }
    
    // Overall disclaimer
    if (data.disclaimer) {
        output += `<div class="disclaimer-box">`;
        output += `<strong>📝 Final Disclaimer:</strong><br>`;
        output += `${data.disclaimer}`;
        output += `</div>`;
    }
    
    return output;
}

// Add input validation feedback
inputTextElement.addEventListener('input', function() {
    if (this.value.trim().length > 0 && !consentCheckbox.checked) {
        showStatus("Please check the consent checkbox to enable processing.", "warning");
    } else if (this.value.trim().length === 0) {
        hideStatus();
    }
});

// Initialize - check if there's placeholder text
document.addEventListener('DOMContentLoaded', function() {
    console.log("AI Bureaucracy Simplifier initialized");
    console.log("Demo mode:", DEMO_MODE ? "Enabled" : "Disabled");
});
