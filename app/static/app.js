/* Pakka web app. Plain JavaScript, no build step.
 *
 * Every voice box can be filled by speaking: through the Wispr Flow API when the
 * server has a key, through the Wispr Flow app's own dictation (it types into any
 * focused field) or, as a last resort, through the browser's speech recognition.
 */
"use strict";

const state = {
  config: null,
  lang: localStorage.getItem("pakka.lang") || "hi",
  pollTimer: null,
  freshStamp: null,
};

// ------------------------------------------------------------------ copy
const I18N = {
  en: {
    nav_home: "Orders",
    nav_new: "New",
    nav_customers: "Customers",
    nav_settings: "Settings",
    hello: "Namaste",
    ask_placeholder: "Ask about your orders",
    ask: "Ask",
    new_order: "New order",
    tomorrow: "Tomorrow",
    deliveries: "deliveries",
    pending_pay: "advance pending",
    read_aloud: "Read aloud",
    needs_check: "New orders",
    upcoming: "Confirmed",
    empty_title: "No orders yet",
    empty_body:
      "In WhatsApp, long-press a customer's voice note, tap Share and choose Pakka.",
    whose: "Whose order is this?",
    new_customer: "New customer",
    name: "Name",
    phone: "Phone (optional)",
    save: "Save",
    play_note: "Play the whole note",
    said: "What the customer said",
    tap_hint: "Tap a line to hear where it was said.",
    timing_estimated:
      "Positions in the audio are estimated. Play around each point to check.",
    heard_by: "Heard by",
    read_in: "{a} s note read in {s} s",
    step_ask: "Ask the customer",
    step_fix: "Fix anything by voice",
    step_confirm: "Confirm and reply",
    fix_placeholder: 'Say the change, like "time shaam 5 baje"',
    check_change: "Check change",
    reply_placeholder: "Say your reply to the customer",
    confirm: "Confirm order",
    send_whatsapp: "Send on WhatsApp",
    copy: "Copy message",
    copied: "Message copied",
    mark_paid: "Advance received",
    mark_delivered: "Mark delivered",
    cancel_order: "Cancel order",
    delete: "Delete order",
    keep_audio: "Keep the voice note after confirming",
    retry: "Read the note again",
    processing: "Listening to the note…",
    unclear:
      "The audio is not clear. Play it, or ask the customer to send it again.",
    failed: "This note could not be read.",
    is_this_right: "Is this right?",
    pay_step: "Payment",
    pay_total: "Total",
    pay_paid: "Paid",
    pay_balance: "Balance",
    pay_due_advance: "Advance due",
    pay_due_balance: "Balance due",
    pay_due_total: "Amount due",
    pay_full: "Paid in full",
    pay_claimed: "Customer says paid. Check your UPI app.",
    pay_received: "Received",
    pay_remove: "Remove",
    pay_record: "Record payment",
    pay_amount: "Amount",
    pay_cash: "Cash",
    pay_upi: "UPI",
    pay_share: "Send pay link",
    pay_link_msg: "Please pay {amount} for your order here: {url}",
    fu_title: "Update to an open order?",
    fu_kind_add:
      "This note adds to an order that is already open. Pick the order:",
    fu_kind_change:
      "This note changes an order that is already open. Pick the order:",
    fu_kind_cancel: "This note cancels an open order. Pick the order:",
    fu_new: "No, it’s a new order",
    fu_done: "Order updated",
    fu_yes: "Yes, update",
    fu_merged: "This note was added to",
    fu_notes: "Follow-up notes",
    fu_from: "From a follow-up note",
    say_yes_no: "Say “yes” or “no”, or tap",
    listening_short: "Listening…",
    not_caught: "Didn’t catch that. Say “yes” or “no” again.",
    heard_you: "Heard",
    yes: "Yes, save",
    no: "No",
    saved: "Saved",
    confirmed_toast: "Order confirmed",
    add_note: "Add a voice note",
    add_note_hint: "Upload or record the customer's voice note.",
    choose_file: "Upload audio",
    record: "Record",
    stop: "Stop recording",
    or_type: "Or say what the customer asked for",
    note_placeholder: "Speak or paste the customer's message",
    read_note: "Make order card",
    business_name: "Business name",
    upi: "UPI ID for payments",
    language: "App language",
    owner_phone: "Your phone",
    customers_title: "Customers",
    settings_title: "Settings",
    services: "Voice services",
    wispr_on: "Wispr Flow",
    wispr_off: "Speak with Wispr Flow or the mic",
    received: "Received",
    missing_time: "Delivery ka time kya rakhna hai?",
    missing_date: "Delivery kis din chahiye?",
    missing_item: "Kya order karna hai?",
    missing_quantity: "Kitna chahiye?",
    missing_advance: "Advance kitna bhejenge?",
    order: "Order",
    token_title: "Enter the access token",
    delete_q: "Delete this order?",
    back: "Orders",
    stamp: "PAKKA",
    no_customer: "Customer not set",
    st_check: "Check",
    st_missing: "Missing",
    tape_title: "Where it was said",
    tape_text: "Where it sits in the message",
    no_day: "No day set",
    day_today: "Today",
    day_tomorrow: "Tomorrow",
    no_time: "No time",
  },
  hi: {
    nav_home: "Orders",
    nav_new: "Naya",
    nav_customers: "Customers",
    nav_settings: "Settings",
    hello: "Namaste",
    ask_placeholder: "Orders ke baare mein poochhiye",
    ask: "Poochho",
    new_order: "Naya order",
    tomorrow: "Kal",
    deliveries: "delivery",
    pending_pay: "advance baaki",
    read_aloud: "Sunao",
    needs_check: "Naye orders",
    upcoming: "Pakka orders",
    empty_title: "Abhi koi order nahi",
    empty_body:
      "WhatsApp mein customer ka voice note dabake rakhiye, Share dabaiye aur Pakka chuniye.",
    whose: "Kiska order hai?",
    new_customer: "Naya customer",
    name: "Naam",
    phone: "Phone (optional)",
    save: "Save karo",
    play_note: "Poora note suno",
    said: "Customer ne kya kaha",
    tap_hint: "Line par tap karke suniye ki kahan kaha tha.",
    timing_estimated:
      "Audio mein jagah andaaze se hai. Aas-paas sunkar check kijiye.",
    heard_by: "Kisne suna",
    read_in: "{a} sec ka note {s} sec mein padha",
    step_ask: "Customer se poochho",
    step_fix: "Bolkar badlo",
    step_confirm: "Pakka karo aur reply bhejo",
    fix_placeholder: 'Badlaav boliye, jaise "time shaam 5 baje"',
    check_change: "Check karo",
    reply_placeholder: "Customer ko reply boliye",
    confirm: "Order pakka karo",
    send_whatsapp: "WhatsApp par bhejo",
    copy: "Message copy karo",
    copied: "Message copy ho gaya",
    mark_paid: "Advance mil gaya",
    mark_delivered: "Deliver ho gaya",
    cancel_order: "Order cancel karo",
    delete: "Order delete karo",
    keep_audio: "Pakka karne ke baad bhi voice note rakho",
    retry: "Note dobara padho",
    processing: "Note sun raha hoon…",
    unclear:
      "Awaaz saaf nahi hai. Note suniye, ya customer se dobara bhejne ko kahiye.",
    failed: "Ye note padh nahi paaya.",
    is_this_right: "Sahi hai?",
    pay_step: "Payment",
    pay_total: "Total",
    pay_paid: "Mila",
    pay_balance: "Baaki",
    pay_due_advance: "Advance baaki",
    pay_due_balance: "Baaki payment",
    pay_due_total: "Payment baaki",
    pay_full: "Pura payment mil gaya",
    pay_claimed: "Customer keh rahe hain bhej diya. UPI app mein check kijiye.",
    pay_received: "Mil gaya",
    pay_remove: "Hatao",
    pay_record: "Payment likho",
    pay_amount: "Kitna",
    pay_cash: "Cash",
    pay_upi: "UPI",
    pay_share: "Pay link bhejo",
    pay_link_msg: "Aapke order ka {amount} payment yahan kijiye: {url}",
    fu_title: "Pehle wale order ka update?",
    fu_kind_add: "Yeh note pehle se khule order mein jodta hai. Order chuniye:",
    fu_kind_change:
      "Yeh note pehle se khule order ko badalta hai. Order chuniye:",
    fu_kind_cancel: "Yeh note ek khula order cancel karta hai. Order chuniye:",
    fu_new: "Nahi, yeh naya order hai",
    fu_done: "Order update ho gaya",
    fu_yes: "Haan, update karo",
    fu_merged: "Yeh note joda gaya",
    fu_notes: "Baad ke notes",
    fu_from: "Baad ke note se",
    say_yes_no: "“Haan” ya “nahi” boliye, ya tap kijiye",
    listening_short: "Sun raha hai…",
    not_caught: "Samajh nahi aaya. Phir se “haan” ya “nahi” boliye.",
    heard_you: "Suna",
    yes: "Haan, save karo",
    no: "Nahi",
    saved: "Save ho gaya",
    confirmed_toast: "Order pakka ho gaya",
    add_note: "Voice note jodo",
    add_note_hint: "Customer ka voice note upload ya record kijiye.",
    choose_file: "Audio upload karo",
    record: "Record karo",
    stop: "Recording roko",
    or_type: "Ya customer ki baat boliye",
    note_placeholder: "Customer ka message boliye ya paste kijiye",
    read_note: "Order card banao",
    business_name: "Business ka naam",
    upi: "Payment ke liye UPI ID",
    language: "App ki bhasha",
    owner_phone: "Aapka phone",
    customers_title: "Customers",
    settings_title: "Settings",
    services: "Voice services",
    wispr_on: "Wispr Flow",
    wispr_off: "Wispr Flow ya mic se boliye",
    received: "Aaya",
    missing_time: "Delivery ka time kya rakhna hai?",
    missing_date: "Delivery kis din chahiye?",
    missing_item: "Kya order karna hai?",
    missing_quantity: "Kitna chahiye?",
    missing_advance: "Advance kitna bhejenge?",
    order: "Order",
    token_title: "Access token daaliye",
    delete_q: "Ye order delete karein?",
    back: "Orders",
    stamp: "PAKKA",
    no_customer: "Customer nahi chuna",
    st_check: "Check karo",
    st_missing: "Nahi mila",
    tape_title: "Kahan bola",
    tape_text: "Message mein kahan hai",
    no_day: "Din tay nahi",
    day_today: "Aaj",
    day_tomorrow: "Kal",
    no_time: "Time nahi",
  },
  kn: {
    nav_home: "ಆರ್ಡರ್",
    nav_new: "ಹೊಸ",
    nav_customers: "ಗ್ರಾಹಕರು",
    nav_settings: "ಸೆಟ್ಟಿಂಗ್ಸ್",
    hello: "ನಮಸ್ಕಾರ",
    ask_placeholder: "ಆರ್ಡರ್ ಬಗ್ಗೆ ಕೇಳಿ",
    ask: "ಕೇಳಿ",
    new_order: "ಹೊಸ ಆರ್ಡರ್",
    tomorrow: "ನಾಳೆ",
    deliveries: "ಡೆಲಿವರಿ",
    pending_pay: "ಮುಂಗಡ ಬಾಕಿ",
    read_aloud: "ಕೇಳಿಸಿ",
    needs_check: "ಹೊಸ ಆರ್ಡರ್",
    upcoming: "ಪಕ್ಕಾ ಆರ್ಡರ್",
    empty_title: "ಇನ್ನೂ ಆರ್ಡರ್ ಇಲ್ಲ",
    empty_body: "WhatsApp ನಲ್ಲಿ ವಾಯ್ಸ್ ನೋಟ್ ಒತ್ತಿ ಹಿಡಿದು Share ಮಾಡಿ, Pakka ಆಯ್ಕೆಮಾಡಿ.",
    whose: "ಯಾರ ಆರ್ಡರ್?",
    new_customer: "ಹೊಸ ಗ್ರಾಹಕ",
    name: "ಹೆಸರು",
    phone: "ಫೋನ್ (ಐಚ್ಛಿಕ)",
    save: "ಉಳಿಸಿ",
    play_note: "ಪೂರ್ತಿ ನೋಟ್ ಕೇಳಿ",
    said: "ಗ್ರಾಹಕರು ಹೇಳಿದ್ದು",
    tap_hint: "ಸಾಲಿನ ಮೇಲೆ ಒತ್ತಿ ಕೇಳಿ.",
    timing_estimated: "ಆಡಿಯೋದಲ್ಲಿನ ಸ್ಥಾನ ಅಂದಾಜು. ಸುತ್ತಮುತ್ತ ಕೇಳಿ ಪರಿಶೀಲಿಸಿ.",
    heard_by: "ಕೇಳಿದ್ದು",
    read_in: "{a} ಸೆ. ನೋಟ್ {s} ಸೆ.ನಲ್ಲಿ ಓದಿದೆ",
    step_ask: "ಗ್ರಾಹಕರನ್ನು ಕೇಳಿ",
    step_fix: "ಮಾತಿನಲ್ಲಿ ಬದಲಿಸಿ",
    step_confirm: "ಪಕ್ಕಾ ಮಾಡಿ, ಉತ್ತರಿಸಿ",
    fix_placeholder: 'ಬದಲಾವಣೆ ಹೇಳಿ, ಉದಾ: "ಸಂಜೆ 5 ಗಂಟೆ"',
    check_change: "ಪರಿಶೀಲಿಸಿ",
    reply_placeholder: "ಗ್ರಾಹಕರಿಗೆ ಉತ್ತರ ಹೇಳಿ",
    confirm: "ಆರ್ಡರ್ ಪಕ್ಕಾ ಮಾಡಿ",
    send_whatsapp: "WhatsApp ನಲ್ಲಿ ಕಳುಹಿಸಿ",
    copy: "ಕಾಪಿ ಮಾಡಿ",
    copied: "ಕಾಪಿ ಆಯಿತು",
    mark_paid: "ಮುಂಗಡ ಬಂತು",
    mark_delivered: "ಡೆಲಿವರಿ ಆಯಿತು",
    cancel_order: "ಆರ್ಡರ್ ರದ್ದು",
    delete: "ಅಳಿಸಿ",
    keep_audio: "ವಾಯ್ಸ್ ನೋಟ್ ಇಟ್ಟುಕೊಳ್ಳಿ",
    retry: "ಮತ್ತೆ ಓದಿ",
    processing: "ನೋಟ್ ಕೇಳುತ್ತಿದ್ದೇನೆ…",
    unclear: "ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ.",
    failed: "ಈ ನೋಟ್ ಓದಲಾಗಲಿಲ್ಲ.",
    is_this_right: "ಸರಿನಾ?",
    pay_step: "ಪಾವತಿ",
    pay_total: "ಒಟ್ಟು",
    pay_paid: "ಬಂದಿದೆ",
    pay_balance: "ಬಾಕಿ",
    pay_due_advance: "ಮುಂಗಡ ಬಾಕಿ",
    pay_due_balance: "ಬಾಕಿ ಪಾವತಿ",
    pay_due_total: "ಪಾವತಿ ಬಾಕಿ",
    pay_full: "ಪೂರ್ತಿ ಪಾವತಿ ಬಂದಿದೆ",
    pay_claimed: "ಗ್ರಾಹಕರು ಕಳುಹಿಸಿದ್ದೇವೆ ಅಂತಾರೆ. UPI ಆ್ಯಪ್ ನೋಡಿ.",
    pay_received: "ಬಂತು",
    pay_remove: "ತೆಗೆ",
    pay_record: "ಪಾವತಿ ಬರೆಯಿರಿ",
    pay_amount: "ಮೊತ್ತ",
    pay_cash: "ನಗದು",
    pay_upi: "UPI",
    pay_share: "ಪೇ ಲಿಂಕ್ ಕಳುಹಿಸಿ",
    pay_link_msg: "ನಿಮ್ಮ ಆರ್ಡರ್‌ನ {amount} ಇಲ್ಲಿ ಪಾವತಿಸಿ: {url}",
    fu_title: "ಹಳೆಯ ಆರ್ಡರ್‌ಗೆ ಅಪ್‌ಡೇಟ್?",
    fu_kind_add: "ಈ ನೋಟ್ ತೆರೆದಿರುವ ಆರ್ಡರ್‌ಗೆ ಸೇರಿಸುತ್ತದೆ. ಆರ್ಡರ್ ಆರಿಸಿ:",
    fu_kind_change: "ಈ ನೋಟ್ ತೆರೆದಿರುವ ಆರ್ಡರ್ ಬದಲಿಸುತ್ತದೆ. ಆರ್ಡರ್ ಆರಿಸಿ:",
    fu_kind_cancel: "ಈ ನೋಟ್ ತೆರೆದಿರುವ ಆರ್ಡರ್ ರದ್ದು ಮಾಡುತ್ತದೆ. ಆರ್ಡರ್ ಆರಿಸಿ:",
    fu_new: "ಇಲ್ಲ, ಇದು ಹೊಸ ಆರ್ಡರ್",
    fu_done: "ಆರ್ಡರ್ ಅಪ್‌ಡೇಟ್ ಆಯ್ತು",
    fu_yes: "ಹೌದು, ಅಪ್‌ಡೇಟ್ ಮಾಡಿ",
    fu_merged: "ಈ ನೋಟ್ ಸೇರಿಸಲಾಗಿದೆ",
    fu_notes: "ನಂತರದ ನೋಟ್‌ಗಳು",
    fu_from: "ನಂತರದ ನೋಟ್‌ನಿಂದ",
    say_yes_no: "“ಹೌದು” ಅಥವಾ “ಇಲ್ಲ” ಎನ್ನಿ, ಅಥವಾ ಒತ್ತಿ",
    listening_short: "ಕೇಳುತ್ತಿದೆ…",
    not_caught: "ಅರ್ಥ ಆಗಲಿಲ್ಲ. ಮತ್ತೆ “ಹೌದು” ಅಥವಾ “ಇಲ್ಲ” ಎನ್ನಿ.",
    heard_you: "ಕೇಳಿದ್ದು",
    yes: "ಹೌದು, ಉಳಿಸಿ",
    no: "ಇಲ್ಲ",
    saved: "ಉಳಿಸಲಾಗಿದೆ",
    confirmed_toast: "ಆರ್ಡರ್ ಪಕ್ಕಾ",
    add_note: "ವಾಯ್ಸ್ ನೋಟ್ ಸೇರಿಸಿ",
    add_note_hint: "ಗ್ರಾಹಕರ ವಾಯ್ಸ್ ನೋಟ್ ಅಪ್‌ಲೋಡ್ ಅಥವಾ ರೆಕಾರ್ಡ್ ಮಾಡಿ.",
    choose_file: "ಆಡಿಯೋ ಅಪ್‌ಲೋಡ್",
    record: "ರೆಕಾರ್ಡ್",
    stop: "ನಿಲ್ಲಿಸಿ",
    or_type: "ಅಥವಾ ಗ್ರಾಹಕರ ಮಾತು ಹೇಳಿ",
    note_placeholder: "ಗ್ರಾಹಕರ ಸಂದೇಶ ಹೇಳಿ ಅಥವಾ ಪೇಸ್ಟ್ ಮಾಡಿ",
    read_note: "ಆರ್ಡರ್ ಕಾರ್ಡ್ ಮಾಡಿ",
    business_name: "ವ್ಯಾಪಾರದ ಹೆಸರು",
    upi: "UPI ID",
    language: "ಆಪ್ ಭಾಷೆ",
    owner_phone: "ನಿಮ್ಮ ಫೋನ್",
    customers_title: "ಗ್ರಾಹಕರು",
    settings_title: "ಸೆಟ್ಟಿಂಗ್ಸ್",
    services: "ಧ್ವನಿ ಸೇವೆಗಳು",
    wispr_on: "Wispr Flow",
    wispr_off: "Wispr Flow ಅಥವಾ ಮೈಕ್ ಬಳಸಿ",
    received: "ಬಂದದ್ದು",
    missing_time: "ಡೆಲಿವರಿ ಸಮಯ ಎಷ್ಟು?",
    missing_date: "ಯಾವ ದಿನ ಬೇಕು?",
    missing_item: "ಏನು ಬೇಕು?",
    missing_quantity: "ಎಷ್ಟು ಬೇಕು?",
    missing_advance: "ಮುಂಗಡ ಎಷ್ಟು?",
    order: "ಆರ್ಡರ್",
    token_title: "ಟೋಕನ್ ನಮೂದಿಸಿ",
    delete_q: "ಈ ಆರ್ಡರ್ ಅಳಿಸಬೇಕೆ?",
    back: "ಆರ್ಡರ್",
    stamp: "PAKKA",
    no_customer: "ಗ್ರಾಹಕರನ್ನು ಆಯ್ಕೆ ಮಾಡಿಲ್ಲ",
    st_check: "ಪರಿಶೀಲಿಸಿ",
    st_missing: "ಇಲ್ಲ",
    tape_title: "ಎಲ್ಲಿ ಹೇಳಿದ್ದು",
    tape_text: "ಸಂದೇಶದಲ್ಲಿ ಎಲ್ಲಿದೆ",
    no_day: "ದಿನ ಇಲ್ಲ",
    day_today: "ಇಂದು",
    day_tomorrow: "ನಾಳೆ",
    no_time: "ಸಮಯ ಇಲ್ಲ",
  },
};
const FIELD_LABELS = {
  en: {
    item: "Item",
    quantity: "Quantity",
    delivery_date: "Day",
    delivery_time: "Time",
    address: "Address",
    advance: "Advance",
    paid: "Paid",
    recurrence: "Repeats",
    price: "Price",
    notes: "Notes",
    customer_name: "Name said",
  },
  hi: {
    item: "Item",
    quantity: "Kitna",
    delivery_date: "Din",
    delivery_time: "Time",
    address: "Address",
    advance: "Advance",
    paid: "Bhej diya",
    recurrence: "Har baar",
    price: "Price",
    notes: "Notes",
    customer_name: "Naam",
  },
  kn: {
    item: "ಐಟಂ",
    quantity: "ಪ್ರಮಾಣ",
    delivery_date: "ದಿನ",
    delivery_time: "ಸಮಯ",
    address: "ವಿಳಾಸ",
    advance: "ಮುಂಗಡ",
    paid: "ಪಾವತಿ",
    recurrence: "ಪುನರಾವರ್ತನೆ",
    price: "ಬೆಲೆ",
    notes: "ಟಿಪ್ಪಣಿ",
    customer_name: "ಹೆಸರು",
  },
};
const STATE_LABELS = {
  en: {
    processing: "Reading",
    followup: "Update?",
    merged: "Added",
    draft: "Ready to confirm",
    check: "To check",
    unclear: "Not clear",
    failed: "Failed",
    confirmed: "Pakka",
    delivered: "Delivered",
    cancelled: "Cancelled",
  },
  hi: {
    processing: "Padh raha",
    followup: "Update?",
    merged: "Jod diya",
    draft: "Pakka karna hai",
    check: "Check karo",
    unclear: "Saaf nahi",
    failed: "Fail",
    confirmed: "Pakka",
    delivered: "Delivered",
    cancelled: "Cancel",
  },
  kn: {
    followup: "ಅಪ್‌ಡೇಟ್?",
    merged: "ಸೇರಿಸಲಾಗಿದೆ",
    processing: "ಓದುತ್ತಿದೆ",
    draft: "ಪಕ್ಕಾ ಮಾಡಿ",
    check: "ಪರಿಶೀಲಿಸಿ",
    unclear: "ಸ್ಪಷ್ಟವಿಲ್ಲ",
    failed: "ವಿಫಲ",
    confirmed: "ಪಕ್ಕಾ",
    delivered: "ಡೆಲಿವರಿ",
    cancelled: "ರದ್ದು",
  },
};
const FIELD_ORDER = [
  "item",
  "quantity",
  "delivery_date",
  "delivery_time",
  "address",
  "advance",
  "paid",
  "recurrence",
  "price",
  "notes",
  "customer_name",
];
const SPEECH_LANG = { en: "en-IN", hi: "hi-IN", kn: "kn-IN" };
// Hinglish readers read Roman script, so dates use the Indian English format.
const DATE_LOCALE = { en: "en-IN", hi: "en-IN", kn: "kn-IN" };
const tr = (k) => (I18N[state.lang] && I18N[state.lang][k]) || I18N.en[k] || k;
const stateLabel = (s) => (STATE_LABELS[state.lang] || STATE_LABELS.en)[s] || s;

// ------------------------------------------------------------------ dom helpers
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k.startsWith("on") && typeof v === "function")
      el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, "");
    else el.setAttribute(k, v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}
const $ = (sel, root = document) => root.querySelector(sel);

const ICONS = {
  home: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z",
  plus: "M12 5v14M5 12h14",
  users:
    "M16 19v-1.5a3.5 3.5 0 0 0-3.5-3.5h-5A3.5 3.5 0 0 0 4 17.5V19M10 10.5a3.25 3.25 0 1 0 0-6.5 3.25 3.25 0 0 0 0 6.5M20 19v-1.5a3.5 3.5 0 0 0-2.5-3.35M15.5 4.15a3.25 3.25 0 0 1 0 6.2",
  settings: "M4 7h10M18 7h2M4 17h4M12 17h8M14 4.5v5M8 14.5v5",
  mic: "M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21",
  play: "M8 5.5v13l11-6.5z",
  alert:
    "M12 8v5M12 16.5v.5M10.3 3.9 2.5 17.5A2 2 0 0 0 4.2 20.5h15.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z",
  back: "M15 5l-7 7 7 7",
  send: "M4 12 20 4l-4 16-4-7zM12 13l8-9",
  copy: "M9 9h10v11H9zM5 15V4h10",
  speaker: "M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12",
  upload: "M12 16V4M7 9l5-5 5 5M5 20h14",
  check: "M5 12.5 10 17 19 7",
};
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", name === "play" ? "currentColor" : "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2.2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", ICONS[name]);
  svg.append(p);
  return svg;
}

function toast(msg, ms = 2600) {
  const el = $("#toast");
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => (el.hidden = true), ms);
}

// Resolves when the voice has finished, so listening never hears Pakka's own read-back.
function speak(text) {
  if (!("speechSynthesis" in window) || !text) return Promise.resolve();
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = SPEECH_LANG[state.lang] || "hi-IN";
  u.rate = 0.95;
  return new Promise((resolve) => {
    const done = () => {
      clearTimeout(guard);
      resolve();
    };
    // some phones never fire "end" when no voice exists for the language
    const guard = setTimeout(done, 1500 + text.length * 90);
    u.onend = done;
    u.onerror = done;
    window.speechSynthesis.speak(u);
  });
}

// ------------------------------------------------------------------ spoken yes / no
// Listens once for a short answer. The browser's own recogniser is used when there is one;
// otherwise a short clip goes to Wispr Flow. The server decides yes / no / unclear.
function canListen() {
  const hasBrowser = !!(
    window.SpeechRecognition || window.webkitSpeechRecognition
  );
  const hasWispr =
    state.config.wispr && !!navigator.mediaDevices && "MediaRecorder" in window;
  return hasBrowser || hasWispr;
}

function listenOnce(signal, { readback, orderId }) {
  const Recognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  if (Recognition) {
    return new Promise((resolve) => {
      const rec = new Recognition();
      rec.lang = SPEECH_LANG[state.lang] || "hi-IN";
      rec.interimResults = false;
      rec.maxAlternatives = 3;
      let heard = "";
      rec.onresult = (e) => (heard = e.results[0][0].transcript || "");
      rec.onerror = () => resolve(null);
      rec.onend = () => resolve(heard ? { text: heard } : null);
      signal.addEventListener("abort", () => rec.abort(), { once: true });
      rec.start();
    });
  }
  return recordShortAnswer(signal).then((blob) => {
    if (!blob) return null;
    const fd = new FormData();
    fd.append("file", blob, "answer.webm");
    fd.append("lang", state.lang);
    fd.append("readback", readback || "");
    if (orderId) fd.append("order_id", orderId);
    return { form: fd };
  });
}

// Records until about a second of quiet after speech, or five seconds at most.
async function recordShortAnswer(signal) {
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true },
    });
  } catch {
    return null;
  }
  const chunks = [];
  const rec = new MediaRecorder(stream);
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const analyser = ctx.createAnalyser();
  ctx.createMediaStreamSource(stream).connect(analyser);
  const buf = new Uint8Array(analyser.fftSize);
  let spoke = false;
  let quietSince = performance.now();
  const started = performance.now();
  return new Promise((resolve) => {
    const finish = () => rec.state === "recording" && rec.stop();
    const tick = setInterval(() => {
      analyser.getByteTimeDomainData(buf);
      let peak = 0;
      for (const v of buf) peak = Math.max(peak, Math.abs(v - 128));
      const now = performance.now();
      if (peak > 18) {
        spoke = true;
        quietSince = now;
      }
      if ((spoke && now - quietSince > 1000) || now - started > 5000) finish();
    }, 80);
    signal.addEventListener("abort", finish, { once: true });
    rec.onstop = () => {
      clearInterval(tick);
      stream.getTracks().forEach((t) => t.stop());
      ctx.close();
      resolve(
        spoke && !signal.aborted
          ? new Blob(chunks, { type: rec.mimeType || "audio/webm" })
          : null,
      );
    };
    rec.start();
  });
}

async function hearYesNo(signal, opts) {
  const got = await listenOnce(signal, opts);
  if (!got || signal.aborted) return { answer: null, heard: "" };
  const fd = got.form || new FormData();
  if (got.text) {
    fd.append("text", got.text);
    fd.append("lang", state.lang);
  }
  try {
    return await api("/api/yesno", { method: "POST", body: fd });
  } catch {
    return { answer: null, heard: got.text || "" };
  }
}

function confirmDialog(
  title,
  body,
  { yes, no, listen = false, readback, orderId } = {},
) {
  const dlg = $("#dialog");
  $("#dialog-title").textContent = title;
  const status = h("p", { class: "dialog-listen", "aria-live": "polite" });
  const voice = listen && canListen();
  $("#dialog-body").replaceChildren(
    body instanceof Node ? body : document.createTextNode(body || ""),
    ...(voice ? [status] : []),
  );
  $("#dialog-yes").textContent = yes || tr("yes");
  $("#dialog-no").textContent = no || tr("no");
  const stop = new AbortController();
  return new Promise((resolve) => {
    dlg.addEventListener(
      "close",
      () => {
        stop.abort(); // a tap ends the listening
        resolve(dlg.returnValue === "yes");
      },
      { once: true },
    );
    dlg.returnValue = "";
    dlg.showModal();
    if (!voice) {
      if (listen) speak(readback);
      return;
    }
    // Read the question out, then listen; two tries, then the buttons are the way.
    (async () => {
      status.textContent = tr("say_yes_no");
      await speak(readback || (typeof body === "string" ? body : ""));
      for (let attempt = 0; attempt < 2 && !stop.signal.aborted; attempt++) {
        status.classList.add("on");
        status.textContent = tr("listening_short");
        const r = await hearYesNo(stop.signal, { readback, orderId });
        status.classList.remove("on");
        if (stop.signal.aborted) return;
        if (r.answer === "yes" || r.answer === "no") {
          status.textContent = `${tr("heard_you")}: “${r.heard}”`;
          setTimeout(() => dlg.open && dlg.close(r.answer), 450);
          return;
        }
        status.textContent = tr("not_caught");
        if (attempt === 0) await speak(tr("not_caught"));
      }
      if (!stop.signal.aborted) status.textContent = tr("say_yes_no");
    })();
  });
}

// ------------------------------------------------------------------ api
async function api(path, opts = {}) {
  const init = { headers: {}, credentials: "same-origin", ...opts };
  if (opts.json !== undefined) {
    init.body = JSON.stringify(opts.json);
    init.headers["Content-Type"] = "application/json";
    init.method = init.method || "POST";
  }
  const res = await fetch(path, init);
  if (res.status === 401) {
    await login();
    return api(path, opts);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok)
    throw new Error(
      typeof data.detail === "string" ? data.detail : "Request failed",
    );
  return data;
}

async function login() {
  const input = h("input", {
    type: "password",
    autocomplete: "current-password",
  });
  const ok = await confirmDialog(tr("token_title"), input, { yes: tr("save") });
  if (!ok) throw new Error("Access token required");
  const res = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token: input.value }),
  });
  if (!res.ok) throw new Error("Wrong token");
}

// ------------------------------------------------------------------ voice input
async function dictateWithWispr(mic, input, { purpose, orderId }) {
  if (mic.recorder && mic.recorder.state === "recording") {
    mic.recorder.stop();
    return;
  }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true },
    });
  } catch (err) {
    toast(err.message);
    return;
  }
  const chunks = [];
  const rec = new MediaRecorder(stream);
  mic.recorder = rec;
  rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
  rec.onstop = async () => {
    clearTimeout(mic.limit);
    stream.getTracks().forEach((t) => t.stop());
    mic.classList.remove("listening");
    mic.classList.add("busy");
    const fd = new FormData();
    fd.append(
      "file",
      new Blob(chunks, { type: rec.mimeType || "audio/webm" }),
      "dictation.webm",
    );
    fd.append("purpose", purpose);
    fd.append("lang", state.lang);
    fd.append("before_text", input.value);
    if (orderId) fd.append("order_id", orderId);
    try {
      const r = await api("/api/dictate", { method: "POST", body: fd });
      input.value = input.value
        ? input.value.replace(/\s*$/, " ") + r.text
        : r.text;
      input.focus();
    } catch (err) {
      toast(err.message);
    } finally {
      mic.classList.remove("busy");
    }
  };
  rec.start();
  mic.classList.add("listening");
  mic.limit = setTimeout(
    () => rec.state === "recording" && rec.stop(),
    (state.config.max_dictation_seconds || 120) * 1000,
  );
}

function dictateWithBrowser(mic, input) {
  const Recognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return toast(tr("wispr_off"));
  const rec = new Recognition();
  rec.lang = SPEECH_LANG[state.lang];
  rec.interimResults = true;
  mic.classList.add("listening");
  const base = input.value ? input.value + " " : "";
  rec.onresult = (e) => {
    input.value =
      base +
      Array.from(e.results)
        .map((r) => r[0].transcript)
        .join(" ");
  };
  rec.onend = () => mic.classList.remove("listening");
  rec.onerror = () => mic.classList.remove("listening");
  rec.start();
}

function voiceBox({
  placeholder,
  multiline = false,
  onSubmit,
  submitLabel,
  purpose = "note",
  orderId = null,
  submitClass = "btn btn-primary",
  className = "",
}) {
  const input = multiline
    ? h("textarea", {
        class: "voice-input",
        placeholder,
        rows: 3,
        "aria-label": placeholder,
      })
    : h("input", {
        type: "text",
        class: "voice-input",
        placeholder,
        enterkeyhint: "send",
        "aria-label": placeholder,
      });
  const wispr =
    !!(state.config && state.config.wispr) &&
    !!navigator.mediaDevices &&
    "MediaRecorder" in window;
  const browserSpeech = !!(
    window.SpeechRecognition || window.webkitSpeechRecognition
  );
  const mic = h(
    "button",
    {
      type: "button",
      class: "mic",
      "aria-label": wispr ? "Speak with Wispr Flow" : "Speak",
    },
    icon("mic"),
  );
  if (!wispr && !browserSpeech) mic.hidden = true;
  mic.addEventListener("click", () =>
    wispr
      ? dictateWithWispr(mic, input, { purpose, orderId })
      : dictateWithBrowser(mic, input),
  );
  const submit = h(
    "button",
    { type: "submit", class: submitClass },
    submitLabel,
  );
  const engine = h(
    "span",
    { class: wispr ? "engine on" : "engine" },
    wispr ? tr("wispr_on") : tr("wispr_off"),
  );
  const form = h(
    "form",
    { class: className },
    h("div", { class: "voice" }, input, mic),
    h(
      "div",
      { class: "voice-foot" },
      engine,
      h("span", { class: "grow" }),
      submit,
    ),
  );
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return input.focus();
    submit.disabled = true;
    try {
      await onSubmit(text, input);
    } catch (err) {
      toast(err.message);
    } finally {
      submit.disabled = false;
    }
  });
  if (!multiline)
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        form.requestSubmit();
      }
    });
  return form;
}

// ------------------------------------------------------------------ shared pieces
function waLink(phone, text) {
  const digits = (phone || "").replace(/\D/g, "").replace(/^(\d{10})$/, "91$1");
  return `https://wa.me/${digits}?text=${encodeURIComponent(text)}`;
}

// "Tomorrow (Sun, 6 Dec)" -> "Kal · Sun 6 Dec"; "Sat, 5 Dec" -> "Sat 5 Dec"
function dayLabel(display) {
  if (!display) return tr("no_day");
  const m = display.match(/^(Today|Tomorrow) \((.*)\)$/);
  const clean = (s) => s.replace(/^(\w{3}), /, "$1 ");
  if (m)
    return `${tr(m[1] === "Today" ? "day_today" : "day_tomorrow")} · ${clean(m[2])}`;
  return clean(display);
}

// "17:00" -> ["5:00", "pm"]
function clock(value) {
  const m = /^(\d{1,2}):(\d{2})/.exec(value || "");
  if (!m) return null;
  const hh = Number(m[1]);
  return [`${hh % 12 || 12}:${m[2]}`, hh < 12 ? "am" : "pm"];
}

function whenParts(o) {
  const d = o.fields?.delivery_date;
  const t = o.fields?.delivery_time;
  return [
    d && d.value ? dayLabel(d.display) : "",
    t && t.value ? clock(t.value) : null,
  ];
}

const fmtSecs = (s) =>
  `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const rupees = (n) => `₹${Number(n).toLocaleString("en-IN")}`;

function orderWhat(o) {
  const f = o.fields || {};
  if (o.state === "processing") return tr("processing");
  if (o.state === "unclear") return tr("unclear");
  if (o.state === "failed") return o.error || tr("failed");
  const qty = f.quantity?.value ? f.quantity.display : "";
  const item = f.item?.value ? f.item.display : "";
  const what =
    item && qty.toLowerCase().endsWith(item.toLowerCase())
      ? qty
      : [qty, item].filter(Boolean).join(" ");
  return what || (o.transcript || "").slice(0, 60);
}

function pillFor(o) {
  const flagged = Object.values(o.fields || {}).some((f) => f.status !== "ok");
  const s = o.state === "draft" && flagged ? "check" : o.state;
  const mark = s === "confirmed" ? "check" : s === "check" ? "alert" : null;
  return h(
    "span",
    { class: `tag ${s}` },
    mark ? icon(mark) : null,
    stateLabel(s),
  );
}

// One departure. Inside a day group the group's plate carries the day, so the row shows only the time.
function orderRow(o, { withDay = true } = {}) {
  const [day, time] = whenParts(o);
  const shortDay = day.includes(" · ") ? day.split(" · ")[0] : day;
  const dayLine =
    withDay && shortDay ? h("em", { class: "dep-day" }, shortDay) : null;
  const when = time
    ? h(
        "span",
        { class: "dep-time" },
        time[0],
        h("small", {}, time[1]),
        dayLine,
      )
    : h(
        "span",
        { class: "dep-time" },
        h("span", { class: "none" }, "—"),
        dayLine || h("em", { class: "dep-day" }, tr("no_time")),
      );
  return h(
    "li",
    {},
    h(
      "a",
      { class: "dep", href: `#/orders/${o.id}` },
      when,
      h(
        "span",
        { class: "grow" },
        h(
          "span",
          { class: "who" },
          o.customer_name || `${tr("order")} #${o.id}`,
        ),
        h("span", { class: "what" }, orderWhat(o)),
      ),
      pillFor(o),
    ),
  );
}

function setChrome(path) {
  const items = [
    ["#/", "home", "nav_home"],
    ["#/new", "plus", "nav_new"],
    ["#/customers", "users", "nav_customers"],
    ["#/settings", "settings", "nav_settings"],
  ];
  const current = "#" + (path === "" ? "/" : path);
  const isCurrent = (href) =>
    href === current || (href === "#/" && current.startsWith("#/orders"));
  $("#topnav").replaceChildren(
    ...items.map(([href, , key]) =>
      h(
        "a",
        { href, "aria-current": isCurrent(href) ? "page" : null },
        tr(key),
      ),
    ),
  );
  $("#tabbar").replaceChildren(
    ...items.map(([href, ic, key]) =>
      h(
        "a",
        {
          href,
          class: href === "#/new" ? "tab-new" : null,
          "aria-current": isCurrent(href) ? "page" : null,
        },
        href === "#/new" ? h("span", { class: "pip" }, icon(ic)) : icon(ic),
        h("span", {}, tr(key)),
      ),
    ),
  );
  const n = $("#notice");
  if (state.config && !state.config.speech) {
    n.textContent = state.config.speech_message;
    n.hidden = false;
  } else n.hidden = true;
}

// ------------------------------------------------------------------ views
async function viewHome(root) {
  const [settings, digest, orders] = await Promise.all([
    api("/api/settings"),
    api(`/api/digest?lang=${state.lang}`),
    api("/api/orders?state=processing,draft,unclear,failed,confirmed"),
  ]);
  const today = new Date().toLocaleDateString(DATE_LOCALE[state.lang], {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
  const answer = h("div", { "aria-live": "polite" });
  const pendingTotal = digest.pending.reduce(
    (s, o) => s + Number(o.fields?.advance?.value || 0),
    0,
  );
  const tomorrowDate = new Date(digest.date + "T00:00:00").toLocaleDateString(
    DATE_LOCALE[state.lang],
    { weekday: "short", day: "numeric", month: "short" },
  );

  const side = h(
    "div",
    { class: "side" },
    h(
      "div",
      { class: "greeting" },
      h("h1", {}, `${tr("hello")}, ${settings.business_name}`),
      h("p", {}, today),
    ),
    h(
      "div",
      { class: "ask" },
      voiceBox({
        placeholder: tr("ask_placeholder"),
        submitLabel: tr("ask"),
        purpose: "ask",
        submitClass: "btn btn-primary",
        onSubmit: async (text) => {
          const r = await api("/api/ask", { json: { text, lang: state.lang } });
          answer.replaceChildren(
            h("p", { class: "answer" }, r.answer),
            r.orders.length
              ? h(
                  "div",
                  { class: "board-list", style: "margin-top:.75rem" },
                  h(
                    "ul",
                    { class: "deps" },
                    r.orders.map((o) => orderRow(o)),
                  ),
                )
              : null,
          );
          speak(r.answer);
        },
      }),
      answer,
    ),
    h(
      "div",
      { class: "indicator" },
      h(
        "ul",
        { class: "indicator-rows" },
        h(
          "li",
          {},
          h("span", { class: "k" }, `${tr("tomorrow")}, ${tomorrowDate}`),
          h(
            "span",
            { class: "v num" },
            `${digest.deliveries.length} ${tr("deliveries")}`,
          ),
        ),
        h(
          "li",
          {},
          h("span", { class: "k" }, tr("pending_pay")),
          h(
            "span",
            { class: digest.pending.length ? "v num" : "v quiet num" },
            rupees(pendingTotal),
          ),
        ),
      ),
      h(
        "button",
        {
          class: "speak",
          type: "button",
          onclick: () => speak(digest.text),
          "aria-label": tr("read_aloud"),
          title: tr("read_aloud"),
        },
        icon("speaker"),
      ),
    ),
  );

  const primary = h("div", { class: "primary" });
  root.append(h("div", { class: "layout home" }, side, primary));

  if (!orders.length) {
    primary.append(
      h(
        "div",
        { class: "empty" },
        h("h2", {}, tr("empty_title")),
        h("p", {}, tr("empty_body")),
        h(
          "a",
          { class: "btn btn-board", href: "#/new", style: "margin-top:1rem" },
          icon("plus"),
          tr("new_order"),
        ),
      ),
    );
    return;
  }

  const attention = orders.filter((o) =>
    ["processing", "followup", "draft", "unclear", "failed"].includes(o.state),
  );
  const upcoming = orders.filter((o) => o.state === "confirmed");
  const head = (key, n) =>
    h(
      "div",
      { class: "section-head" },
      h("h2", {}, tr(key)),
      h("span", { class: "count num" }, n),
    );

  if (attention.length) {
    primary.append(
      head("needs_check", attention.length),
      h(
        "div",
        { class: "board-list" },
        h(
          "ul",
          { class: "deps" },
          attention.map((o) => orderRow(o)),
        ),
      ),
    );
  }
  if (upcoming.length) {
    // confirmed orders read as departures: one plate per delivery day, soonest first
    const groups = new Map();
    for (const o of upcoming) {
      const key = o.fields?.delivery_date?.value || "";
      if (!groups.has(key))
        groups.set(key, {
          label: key ? dayLabel(o.fields.delivery_date.display) : tr("no_day"),
          orders: [],
        });
      groups.get(key).orders.push(o);
    }
    const keys = [...groups.keys()].sort(
      (a, b) => (a === "") - (b === "") || a.localeCompare(b),
    );
    const timeOf = (o) => o.fields?.delivery_time?.value || "99:99";
    const list = h("div", { class: "board-list" });
    for (const k of keys) {
      const g = groups.get(k);
      g.orders.sort((a, b) => timeOf(a).localeCompare(timeOf(b)));
      list.append(
        h("h3", { class: "day-plate" }, g.label),
        h(
          "ul",
          { class: "deps" },
          g.orders.map((o) => orderRow(o, { withDay: false })),
        ),
      );
    }
    primary.append(head("upcoming", upcoming.length), list);
  }
}

async function viewNew(root, params) {
  // A note shared before sign-in waits in the inbox; claim it now that the app is signed in.
  const share = params.get("share");
  if (share && /^[0-9a-f]{32}$/.test(share)) {
    try {
      const r = await api(`/api/shares/${share}/claim`, { method: "POST" });
      history.replaceState(null, "", `#/orders/${r.id}`);
      return viewOrder(root, r.id);
    } catch (err) {
      toast(err.message);
    }
  }
  if (params.get("error"))
    toast(
      params.get("error") === "503"
        ? state.config.speech_message
        : tr("failed"),
    );
  const customers = await api("/api/customers");
  const picker = h(
    "select",
    { class: "field", id: "new-customer" },
    h("option", { value: "" }, tr("no_customer")),
    customers.map((c) => h("option", { value: c.id }, c.name)),
  );
  const speechOn = state.config.speech;
  const file = h("input", {
    type: "file",
    accept: "audio/*,.opus,.ogg,.m4a,.mp3,.aac,.amr,.wav",
    hidden: true,
  });
  const uploadBtn = h(
    "button",
    {
      class: "btn",
      type: "button",
      disabled: !speechOn,
      onclick: () => file.click(),
    },
    icon("upload"),
    tr("choose_file"),
  );
  const recBtn = h(
    "button",
    {
      class: "btn",
      type: "button",
      disabled: !speechOn || !navigator.mediaDevices,
    },
    icon("mic"),
    tr("record"),
  );
  let recorder = null;

  async function upload(blob, name) {
    const fd = new FormData();
    fd.append("file", blob, name);
    if (picker.value) fd.append("customer_id", picker.value);
    try {
      const r = await api("/api/orders/audio", { method: "POST", body: fd });
      location.hash = `#/orders/${r.id}`;
    } catch (err) {
      toast(err.message);
    }
  }
  file.addEventListener(
    "change",
    () => file.files[0] && upload(file.files[0], file.files[0].name),
  );
  recBtn.addEventListener("click", async () => {
    if (recorder && recorder.state === "recording") {
      recorder.stop();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks = [];
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        recBtn.lastChild.textContent = tr("record");
        upload(
          new Blob(chunks, { type: recorder.mimeType || "audio/webm" }),
          "recording.webm",
        );
      };
      recorder.start();
      recBtn.lastChild.textContent = tr("stop");
    } catch (err) {
      toast(err.message);
    }
  });

  root.append(
    h("h1", { class: "page-title" }, tr("new_order")),
    h(
      "div",
      { class: "stack-l" },
      h("div", {}, h("label", { for: "new-customer" }, tr("whose")), picker),
      h(
        "section",
        { class: "panel stack" },
        h("h2", {}, tr("add_note")),
        h(
          "p",
          { class: "muted" },
          speechOn ? tr("add_note_hint") : state.config.speech_message,
        ),
        h("div", { class: "row" }, uploadBtn, recBtn, file),
      ),
      h(
        "section",
        { class: "panel stack" },
        h("h2", {}, tr("or_type")),
        voiceBox({
          placeholder: tr("note_placeholder"),
          multiline: true,
          submitLabel: tr("read_note"),
          purpose: "note",
          onSubmit: async (text) => {
            const o = await api("/api/orders/text", {
              json: {
                text,
                customer_id: picker.value ? Number(picker.value) : null,
              },
            });
            location.hash = `#/orders/${o.id}`;
          },
        }),
      ),
    ),
  );
}

function transcriptView(transcript, f) {
  const p = h("p", { class: "transcript" });
  if (!transcript) return p;
  if (!f || f.start == null) {
    p.textContent = `“${transcript}”`;
    return p;
  }
  p.append(
    "“",
    transcript.slice(0, f.start),
    h("mark", {}, transcript.slice(f.start, f.end)),
    transcript.slice(f.end),
    "”",
  );
  return p;
}

/* The voice tape: one pin per extracted detail, placed where it was said. For an
 * audio note the axis is seconds and a red head follows playback; for typed or
 * dictated text the axis is the position in the message. Pins that overlap stack in
 * lanes. The rows below carry the same actions for keyboard and screen readers. */
function tapeView(o, fields, labels, player, onPick) {
  const audio = !!player;
  const pos = (f) => (audio ? [f.t_start, f.t_end] : [f.start, f.end]);
  const items = FIELD_ORDER.filter(
    (k) =>
      fields[k] &&
      !fields[k].from_order && // said in a follow-up note, not on this tape
      pos(fields[k])[0] != null &&
      pos(fields[k])[1] != null,
  ).map((k) => ({
    key: k,
    f: fields[k],
    s: pos(fields[k])[0],
    e: pos(fields[k])[1],
  }));
  if (!items.length) return null;
  const maxEnd = Math.max(...items.map((i) => i.e), 1);
  const total = () =>
    audio && Number.isFinite(player.duration) && player.duration > 0
      ? player.duration
      : audio
        ? maxEnd + 0.5
        : Math.max((o.transcript || "").length, maxEnd);

  const track = h("div", { class: "tape-track", "aria-hidden": "true" });
  const playhead = audio
    ? h("span", { class: "tape-head-pos", style: "left:0%" })
    : null;
  const pins = new Map();
  const endLabel = h("span", {}, audio ? fmtSecs(maxEnd + 0.5) : "");
  const lead = h("span", {}, audio ? "0:00" : "");

  function layout() {
    const t = total();
    endLabel.textContent = audio ? fmtSecs(t) : "";
    track.replaceChildren();
    // The chip carries the label at its natural width; a thin span under it shows
    // the stretch of the note the detail covers. Chips that would collide drop a lane.
    const trackPx = track.clientWidth || 300;
    const laneEnd = [];
    for (const it of items.slice().sort((a, b) => a.s - b.s)) {
      const label = labels[it.key] || it.key;
      const chipPx = label.length * 7.4 + 16;
      const startPx = (it.s / t) * trackPx;
      const chipLeft = Math.max(0, Math.min(startPx, trackPx - chipPx));
      const spanLeft = Math.min(Math.max((it.s / t) * 100, 0), 99);
      const spanWidth = Math.min(
        Math.max(((it.e - it.s) / t) * 100, 1.5),
        100 - spanLeft,
      );
      let lane = laneEnd.findIndex((end) => chipLeft >= end + 4);
      if (lane === -1) {
        lane = laneEnd.length;
        laneEnd.push(0);
      }
      laneEnd[lane] = chipLeft + chipPx;
      const cls = `tape-pin ${it.f.status !== "ok" ? "check" : ""}`.trim();
      const pin = h(
        "button",
        {
          type: "button",
          tabindex: "-1",
          class: cls,
          title: `${label}: ${it.f.display}`,
          style: `left:${chipLeft}px`,
        },
        label,
      );
      const span = h("i", {
        class: `tape-span ${it.f.status !== "ok" ? "check" : ""}`.trim(),
        style: `left:${spanLeft}%;width:${spanWidth}%`,
      });
      pin.addEventListener("click", () => onPick(it.key));
      pin.dataset.key = it.key;
      pins.set(it.key, pin);
      pins.set(`${it.key}:span`, span);
      let laneEl = track.children[lane];
      if (!laneEl || laneEl.classList.contains("tape-head-pos"))
        laneEl = track.appendChild(h("div", { class: "tape-lane" }));
      laneEl.append(span, pin);
    }
    if (playhead) track.append(playhead);
  }
  layout();
  requestAnimationFrame(layout);
  window.addEventListener("resize", layout);
  if (audio) {
    player.addEventListener("loadedmetadata", layout);
    player.addEventListener("durationchange", layout);
    player.addEventListener("timeupdate", () => {
      playhead.style.left = `${Math.min((player.currentTime / total()) * 100, 100)}%`;
    });
  }
  const el = h(
    "section",
    { class: "tape", "aria-label": audio ? tr("tape_title") : tr("tape_text") },
    h(
      "div",
      { class: "tape-head" },
      h("h2", {}, audio ? tr("tape_title") : tr("tape_text")),
    ),
    track,
    audio ? h("div", { class: "tape-foot" }, lead, endLabel) : null,
  );
  el.setActive = (key) => {
    el.dataset.active = key;
    pins.forEach((p, k) =>
      p.classList.toggle("active", k.split(":")[0] === key),
    );
  };
  return el;
}

async function viewOrder(root, id) {
  let o = await api(`/api/orders/${id}`);
  const labels = FIELD_LABELS[state.lang] || FIELD_LABELS.en;
  root.append(h("a", { class: "back", href: "#/" }, icon("back"), tr("back")));

  if (o.state === "processing") {
    root.append(
      h(
        "div",
        { class: "panel loading" },
        h("span", { class: "spinner" }),
        tr("processing"),
      ),
    );
    state.pollTimer = setTimeout(() => route(), 1500);
    return;
  }

  const primary = h("div", { class: "primary" });
  const side = h("div", { class: "side" });
  root.append(h("div", { class: "layout order" }, primary, side));

  // ---- the name board
  const created = new Date(o.created_at).toLocaleString(
    DATE_LOCALE[state.lang],
    { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" },
  );
  const status =
    o.state === "confirmed"
      ? h(
          "span",
          {
            class:
              state.freshStamp === o.id ? "pakka-plate fresh" : "pakka-plate",
            role: "img",
            "aria-label": stateLabel("confirmed"),
          },
          icon("check"),
          tr("stamp"),
        )
      : pillFor(o);
  state.freshStamp = null;
  primary.append(
    h(
      "header",
      { class: "board" },
      h(
        "div",
        { class: "board-name" },
        h("h1", {}, o.customer_name || `${tr("order")} #${o.id}`),
      ),
      h(
        "div",
        { class: "board-strip" },
        h("p", { class: "num" }, `${tr("received")} ${created}`),
        status,
      ),
    ),
  );

  const hasAudio = o.source === "audio" && o.audio_path;
  const player = hasAudio
    ? h("audio", { src: `/api/orders/${o.id}/audio`, preload: "metadata" })
    : null;
  let stopAt = null;
  if (player)
    player.addEventListener("timeupdate", () => {
      if (stopAt !== null && player.currentTime >= stopAt) {
        player.pause();
        stopAt = null;
      }
    });

  const fields = o.fields || {};
  const said = h("section", { class: "said" });
  const rows = h("ul", { class: "facts" });
  const rowFor = new Map();
  let tape = null;

  // Follow-up notes merged into this order: their words, and their audio for tap-to-hear.
  const fuEntries = o.followup?.merged || [];
  const fuViews = new Map();
  const fuEntry = (id) => fuEntries.find((e) => e.order_id === id);
  const playRange = (p, f) => {
    p.currentTime = Math.max(0, f.t_start - 0.5);
    p.dataset.stopAt = f.t_end + 0.5;
    p.play();
  };

  function activate(key) {
    const f = fields[key];
    if (!f) return;
    rowFor.forEach((li, k) => li.classList.toggle("active", k === key));
    if (tape) tape.setActive(key);
    const t = said.querySelector(".transcript");
    if (f.from_order) {
      if (t) t.replaceWith(transcriptView(o.transcript, null));
      const fu = fuViews.get(f.from_order);
      if (!fu) return;
      fu.box
        .querySelector(".transcript")
        .replaceWith(transcriptView(fu.entry.transcript, f));
      fu.box.scrollIntoView({ block: "nearest", behavior: "smooth" });
      if (fu.player && f.t_start != null) playRange(fu.player, f);
      return;
    }
    if (t) t.replaceWith(transcriptView(o.transcript, f));
    if (player && f.t_start != null) {
      player.currentTime = Math.max(0, f.t_start - 0.5);
      stopAt = f.t_end + 0.5;
      player.play();
    }
  }

  for (const key of FIELD_ORDER) {
    const f = fields[key];
    if (!f) continue;
    // a follow-up only carries what changes; what it leaves out is not missing
    if (o.state === "followup" && f.status === "missing") continue;
    const canPlay = f.from_order
      ? fuEntry(f.from_order)?.audio && f.t_start != null
      : player && f.t_start != null;
    const flagged = f.status !== "ok";
    const li = h("li", { class: `fact ${flagged ? f.status : ""}`.trim() });
    const btn = h(
      "button",
      { type: "button", "aria-label": `${labels[key]}: ${f.display}` },
      h("span", { class: "k" }, labels[key] || key),
      h(
        "span",
        { class: "v" },
        f.display,
        flagged && f.reason ? h("span", { class: "why" }, f.reason) : null,
      ),
      h(
        "span",
        { class: "end" },
        flagged
          ? h(
              "span",
              { class: `tag ${f.status === "missing" ? "missing" : "check"}` },
              f.status === "missing" ? null : icon("alert"),
              tr(f.status === "missing" ? "st_missing" : "st_check"),
            )
          : null,
        canPlay ? icon("play") : null,
      ),
    );
    btn.addEventListener("click", () => activate(key));
    li.append(btn);
    rowFor.set(key, li);
    rows.append(li);
  }

  tape = tapeView(o, fields, labels, player, activate);
  if (tape) primary.append(tape);
  primary.append(rows);

  if (o.transcript) {
    said.append(
      ...[
        h("h2", {}, tr("said")),
        transcriptView(o.transcript, null),
        h("p", { class: "hint", style: "margin-top:.5rem" }, tr("tap_hint")),
        player && o.timing === "estimated"
          ? h("p", { class: "hint" }, tr("timing_estimated"))
          : null,
        o.asr
          ? h(
              "p",
              { class: "hint" },
              `${tr("heard_by")}: ${o.asr
                .split("+")
                .map(
                  (e) =>
                    ({
                      wispr: "Wispr Flow",
                      sarvam: "Sarvam Saaras",
                      "sarvam-translit": "Sarvam",
                      http: "IndicConformer",
                    })[e] || e,
                )
                .join(" + ")}${
                o.process_ms != null && o.audio_seconds
                  ? ` · ${tr("read_in")
                      .replace("{s}", (o.process_ms / 1000).toFixed(1))
                      .replace("{a}", Math.round(o.audio_seconds))}`
                  : ""
              }`,
            )
          : null,
      ].filter(Boolean),
    );
    if (player)
      said.append(
        h(
          "button",
          {
            class: "btn",
            type: "button",
            onclick: () => {
              stopAt = null;
              player.currentTime = 0;
              player.play();
            },
          },
          icon("play"),
          tr("play_note"),
        ),
        player,
      );
    primary.append(said);
  }

  if (fuEntries.length) {
    const list = h(
      "section",
      { class: "said fu-notes" },
      h("h2", {}, tr("fu_notes")),
    );
    for (const entry of fuEntries) {
      const p = entry.audio
        ? h("audio", {
            src: `/api/orders/${entry.order_id}/audio`,
            preload: "none",
          })
        : null;
      if (p)
        p.addEventListener("timeupdate", () => {
          if (p.dataset.stopAt && p.currentTime >= Number(p.dataset.stopAt)) {
            p.pause();
            delete p.dataset.stopAt;
          }
        });
      const when = new Date(entry.at).toLocaleString(DATE_LOCALE[state.lang], {
        day: "numeric",
        month: "short",
        hour: "numeric",
        minute: "2-digit",
      });
      const box = h(
        "div",
        { class: "fu-note" },
        h("p", { class: "hint num" }, when),
        transcriptView(entry.transcript, null),
        p
          ? h(
              "button",
              {
                class: "btn",
                type: "button",
                onclick: () => {
                  delete p.dataset.stopAt;
                  p.currentTime = 0;
                  p.play();
                },
              },
              icon("play"),
              tr("play_note"),
            )
          : null,
        p,
      );
      fuViews.set(entry.order_id, { entry, box, player: p });
      list.append(box);
    }
    primary.append(list);
  }

  const steps = h("div", { class: "stack" });
  side.append(steps);
  let n = 0;

  // ---- a follow-up note: which open order does it update?
  if (o.state === "followup") {
    const ids = o.followup?.candidates || [];
    const targets = (
      await Promise.all(
        ids.map((cid) => api(`/api/orders/${cid}`).catch(() => null)),
      )
    ).filter((t) => t && ["draft", "confirmed"].includes(t.state));
    const addTo = async (t) => {
      const p = await api(`/api/orders/${o.id}/followup/preview`, {
        json: { target_id: t.id, lang: state.lang },
      });
      if (!p.understood) {
        speak(p.readback);
        toast(p.readback);
        return;
      }
      const ok = await confirmDialog(tr("is_this_right"), p.readback, {
        listen: true,
        readback: p.readback,
        orderId: t.id,
        yes: tr("fu_yes"),
      });
      if (!ok) return;
      await api(`/api/orders/${o.id}/followup/merge`, {
        json: { target_id: t.id, lang: state.lang },
      });
      toast(tr("fu_done"));
      location.hash = `#/orders/${t.id}`;
    };
    const kind = o.followup?.kind || "add";
    steps.append(
      h(
        "section",
        { class: "step attention" },
        h(
          "div",
          { class: "step-head" },
          h("span", { class: "step-n" }, ++n),
          h("h2", {}, tr("fu_title")),
        ),
        h("p", {}, tr(`fu_kind_${kind}`)),
        h(
          "div",
          { class: "fu-targets" },
          targets.map((t) =>
            h(
              "button",
              { class: "fu-target", type: "button", onclick: () => addTo(t) },
              h(
                "span",
                { class: "who" },
                t.customer_name || `${tr("order")} #${t.id}`,
              ),
              h("span", { class: "what" }, orderWhat(t)),
              h(
                "span",
                { class: "when num" },
                [whenParts(t)[0], whenParts(t)[1]?.join(" ")]
                  .filter(Boolean)
                  .join(" · "),
              ),
            ),
          ),
        ),
        h(
          "button",
          {
            class: "btn",
            type: "button",
            onclick: async () => {
              await api(`/api/orders/${o.id}/followup/separate`, {
                method: "POST",
              });
              route();
            },
          },
          tr("fu_new"),
        ),
      ),
    );
  }
  if (o.state === "merged" && o.parent_id) {
    steps.append(
      h(
        "section",
        { class: "step" },
        h("p", {}, tr("fu_merged")),
        h(
          "a",
          { class: "btn btn-primary", href: `#/orders/${o.parent_id}` },
          `${tr("order")} #${o.parent_id}`,
        ),
      ),
    );
  }

  // ---- whose order
  if (!o.customer_id && ["draft", "unclear", "failed"].includes(o.state)) {
    const customers = await api("/api/customers");
    const nameIn = h("input", {
      type: "text",
      placeholder: tr("name"),
      "aria-label": tr("name"),
      value: o.fields?.customer_name?.value || "",
    });
    const phoneIn = h("input", {
      type: "tel",
      placeholder: tr("phone"),
      "aria-label": tr("phone"),
      inputmode: "tel",
    });
    const pick = async (cid) => {
      await api(`/api/orders/${o.id}`, {
        method: "PATCH",
        json: { customer_id: cid },
      });
      route();
    };
    steps.append(
      h(
        "section",
        { class: "step attention" },
        h(
          "div",
          { class: "step-head" },
          h("span", { class: "step-n" }, ++n),
          h("h2", {}, tr("whose")),
        ),
        customers.length
          ? h(
              "div",
              { class: "choices", style: "margin-bottom:1rem" },
              customers.slice(0, 8).map((c) =>
                h(
                  "button",
                  {
                    class: "choice",
                    type: "button",
                    onclick: () => pick(c.id),
                  },
                  c.name,
                ),
              ),
            )
          : null,
        h(
          "form",
          {
            class: "stack",
            onsubmit: async (e) => {
              e.preventDefault();
              if (!nameIn.value.trim()) return nameIn.focus();
              const c = await api("/api/customers", {
                json: {
                  name: nameIn.value.trim(),
                  phone: phoneIn.value.trim() || null,
                },
              });
              pick(c.id);
            },
          },
          h("p", { class: "label" }, tr("new_customer")),
          nameIn,
          phoneIn,
          h("button", { class: "btn", type: "submit" }, tr("save")),
        ),
      ),
    );
  }

  if (o.state === "unclear" || o.state === "failed") {
    steps.append(
      h(
        "section",
        { class: "step attention" },
        h(
          "p",
          {},
          o.state === "unclear" ? tr("unclear") : o.error || tr("failed"),
        ),
        o.source === "audio" && o.audio_path
          ? h(
              "button",
              {
                class: "btn",
                type: "button",
                onclick: async () => {
                  await api(`/api/orders/${o.id}/retry`, { method: "POST" });
                  route();
                },
              },
              tr("retry"),
            )
          : null,
      ),
    );
  }

  // ---- ask the customer for what's missing
  const missing = ["item", "quantity", "delivery_date", "delivery_time"].filter(
    (k) => fields[k] && fields[k].status === "missing",
  );
  if (fields.advance && fields.advance.value == null) missing.push("advance");
  if (missing.length && o.state === "draft") {
    const q = missing
      .map((k) => tr("missing_" + k.replace("delivery_", "")))
      .join(" ");
    steps.append(
      h(
        "section",
        { class: "step attention" },
        h(
          "div",
          { class: "step-head" },
          h("span", { class: "step-n" }, ++n),
          h("h2", {}, tr("step_ask")),
        ),
        h("p", {}, q),
        h(
          "a",
          {
            class: "btn btn-board",
            href: waLink(o.customer_phone, q),
            target: "_blank",
            rel: "noopener",
          },
          icon("send"),
          tr("send_whatsapp"),
        ),
      ),
    );
  }

  if (["draft", "confirmed"].includes(o.state)) {
    steps.append(
      h(
        "section",
        { class: "step" },
        h(
          "div",
          { class: "step-head" },
          h("span", { class: "step-n" }, ++n),
          h("h2", {}, tr("step_fix")),
        ),
        voiceBox({
          placeholder: tr("fix_placeholder"),
          submitLabel: tr("check_change"),
          purpose: "fix",
          orderId: o.id,
          submitClass: "btn btn-primary",
          onSubmit: async (text, input) => {
            const p = await api(`/api/orders/${o.id}/command`, {
              json: { text, lang: state.lang },
            });
            if (!p.understood) {
              speak(p.readback);
              toast(p.readback);
              return;
            }
            // Spoken loop: read back, then listen for haan / nahi (taps still work).
            const ok = await confirmDialog(tr("is_this_right"), p.readback, {
              listen: true,
              readback: p.readback,
              orderId: o.id,
            });
            if (!ok) return;
            await api(`/api/orders/${o.id}/apply`, {
              json: { changes: p.changes, mark_paid: p.mark_paid },
            });
            input.value = "";
            toast(tr("saved"));
            route();
          },
        }),
      ),
    );
  }

  if (o.state === "draft") {
    steps.append(
      h(
        "section",
        { class: "step" },
        h(
          "div",
          { class: "step-head" },
          h("span", { class: "step-n" }, ++n),
          h("h2", {}, tr("step_confirm")),
        ),
        voiceBox({
          placeholder: tr("reply_placeholder"),
          multiline: true,
          submitLabel: tr("confirm"),
          purpose: "reply",
          orderId: o.id,
          submitClass: "btn btn-stamp",
          onSubmit: async (text) => {
            const r = await api(`/api/orders/${o.id}/confirm`, {
              json: { reply: text, lang: state.lang },
            });
            speak(r.speech);
            state.freshStamp = o.id;
            toast(tr("confirmed_toast"));
            route();
          },
        }),
        h(
          "label",
          { class: "check-line" },
          h("input", {
            type: "checkbox",
            checked: o.keep_audio,
            onchange: (e) =>
              api(`/api/orders/${o.id}`, {
                method: "PATCH",
                json: { keep_audio: e.target.checked },
              }),
          }),
          tr("keep_audio"),
        ),
      ),
    );
  }

  if (o.state === "confirmed" && o.message) {
    steps.append(
      h(
        "section",
        { class: "step" },
        h("pre", { class: "message" }, o.message),
        h(
          "div",
          { class: "actions" },
          h(
            "a",
            {
              class: "btn btn-stamp",
              href: waLink(o.customer_phone, o.message),
              target: "_blank",
              rel: "noopener",
            },
            icon("send"),
            tr("send_whatsapp"),
          ),
          h(
            "button",
            {
              class: "btn",
              type: "button",
              onclick: async () => {
                await navigator.clipboard.writeText(o.message);
                toast(tr("copied"));
              },
            },
            icon("copy"),
            tr("copy"),
          ),
        ),
      ),
    );
  }

  // ---- payment: total, paid, balance; claims to check; the customer's pay link
  const money = o.money || {};
  const hasMoney =
    money.total != null || money.due > 0 || (o.payments || []).length;
  if (["draft", "confirmed", "delivered"].includes(o.state) && hasMoney) {
    const rs = (v) =>
      v == null
        ? "—"
        : `₹${Number(v).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
    const amountIn = h("input", {
      type: "text",
      inputmode: "decimal",
      class: "pay-amount num",
      placeholder: money.due ? String(money.due) : tr("pay_amount"),
      "aria-label": tr("pay_amount"),
    });
    const methodIn = h(
      "select",
      { class: "field pay-method", "aria-label": tr("pay_upi") },
      h("option", { value: "UPI" }, tr("pay_upi")),
      h("option", { value: "cash" }, tr("pay_cash")),
    );
    const refresh = (r) => {
      toast(tr("saved"));
      route();
      return r;
    };
    const payments = (o.payments || []).map((p, i) =>
      h(
        "li",
        { class: p.confirmed ? "pay-row" : "pay-row claimed" },
        h(
          "span",
          { class: "grow" },
          h("strong", { class: "num" }, p.amount ? rs(p.amount) : "₹?"),
          [
            p.method,
            new Date(p.at).toLocaleDateString(DATE_LOCALE[state.lang], {
              day: "numeric",
              month: "short",
            }),
          ]
            .filter(Boolean)
            .map((x) => ` · ${x}`)
            .join(""),
          p.confirmed ? null : h("span", { class: "why" }, tr("pay_claimed")),
        ),
        p.confirmed
          ? icon("check")
          : h(
              "button",
              {
                class: "btn btn-primary",
                type: "button",
                onclick: async () => {
                  const amount = p.amount || Number(amountIn.value) || null;
                  if (!amount) return amountIn.focus();
                  refresh(
                    await api(`/api/orders/${o.id}/payments/${i}/confirm`, {
                      json: { amount },
                    }),
                  );
                },
              },
              tr("pay_received"),
            ),
        h(
          "button",
          {
            class: "btn btn-quiet",
            type: "button",
            "aria-label": `${tr("pay_remove")} ${rs(p.amount)}`,
            onclick: async () =>
              refresh(
                await api(`/api/orders/${o.id}/payments/${i}`, {
                  method: "DELETE",
                }),
              ),
          },
          tr("pay_remove"),
        ),
      ),
    );
    const sharePay = async () => {
      const { url } = await api(`/api/orders/${o.id}/pay-link`, {
        method: "POST",
      });
      const text = tr("pay_link_msg")
        .replace("{amount}", rs(money.due))
        .replace("{url}", url);
      window.open(waLink(o.customer_phone, text), "_blank", "noopener");
    };
    steps.append(
      h(
        "section",
        { class: "step pay-step" },
        h("h2", {}, tr("pay_step")),
        money.due > 0
          ? h(
              "p",
              { class: "pay-due" },
              h("span", {}, tr(`pay_due_${money.due_kind || "total"}`)),
              h("strong", { class: "num" }, rs(money.due)),
            )
          : money.total != null
            ? h("p", { class: "pay-due done" }, icon("check"), tr("pay_full"))
            : null,
        money.total != null
          ? h(
              "dl",
              { class: "pay-sums num" },
              h("dt", {}, tr("pay_total")),
              h("dd", {}, rs(money.total)),
              h("dt", {}, tr("pay_paid")),
              h("dd", {}, rs(money.paid)),
              h("dt", {}, tr("pay_balance")),
              h("dd", {}, rs(money.balance)),
            )
          : null,
        payments.length ? h("ul", { class: "pay-list" }, payments) : null,
        h(
          "form",
          {
            class: "pay-form",
            onsubmit: async (e) => {
              e.preventDefault();
              const amount = Number(
                (amountIn.value || amountIn.placeholder).replace(/[^\d.]/g, ""),
              );
              if (!amount) return amountIn.focus();
              refresh(
                await api(`/api/orders/${o.id}/payments`, {
                  json: { amount, method: methodIn.value },
                }),
              );
            },
          },
          amountIn,
          methodIn,
          h("button", { class: "btn", type: "submit" }, tr("pay_record")),
        ),
        money.due > 0 && o.state !== "draft"
          ? h(
              "button",
              { class: "btn btn-stamp", type: "button", onclick: sharePay },
              icon("send"),
              tr("pay_share"),
            )
          : null,
      ),
    );
  }

  // ---- order actions
  const act = (label, json, cls = "btn") =>
    h(
      "button",
      {
        class: cls,
        type: "button",
        onclick: async () => {
          await api(`/api/orders/${o.id}`, { method: "PATCH", json });
          toast(tr("saved"));
          route();
        },
      },
      label,
    );
  const actions = h("div", { class: "actions" });
  if (o.state === "confirmed" && fields.advance?.value && !o.advance_paid)
    actions.append(
      act(tr("mark_paid"), { advance_paid: true }, "btn btn-primary"),
    );
  if (o.state === "confirmed")
    actions.append(act(tr("mark_delivered"), { state: "delivered" }));
  if (["draft", "confirmed"].includes(o.state))
    actions.append(
      act(tr("cancel_order"), { state: "cancelled" }, "btn btn-danger"),
    );
  actions.append(
    h(
      "button",
      {
        class: "btn btn-danger",
        type: "button",
        onclick: async () => {
          if (
            !(await confirmDialog(tr("delete_q"), orderWhat(o), {
              yes: tr("delete"),
            }))
          )
            return;
          await api(`/api/orders/${o.id}`, { method: "DELETE" });
          location.hash = "#/";
        },
      },
      tr("delete"),
    ),
  );
  side.append(actions);
}

async function viewCustomers(root) {
  const list = await api("/api/customers");
  const name = h("input", {
    type: "text",
    placeholder: tr("name"),
    "aria-label": tr("name"),
  });
  const phone = h("input", {
    type: "tel",
    placeholder: tr("phone"),
    "aria-label": tr("phone"),
    inputmode: "tel",
  });
  root.append(
    h("h1", { class: "page-title" }, tr("customers_title")),
    list.length
      ? h(
          "ul",
          { class: "people" },
          list.map((c) =>
            h(
              "li",
              {},
              h(
                "div",
                { class: "person" },
                h(
                  "span",
                  {},
                  h("span", { class: "who" }, c.name),
                  h("span", { class: "what num" }, c.phone || "—"),
                ),
                c.phone
                  ? h(
                      "a",
                      {
                        class: "btn btn-quiet",
                        href: waLink(c.phone, ""),
                        target: "_blank",
                        rel: "noopener",
                      },
                      icon("send"),
                      "WhatsApp",
                    )
                  : null,
              ),
            ),
          ),
        )
      : null,
    h(
      "form",
      {
        class: "panel stack",
        style: "margin-top:1.25rem",
        onsubmit: async (e) => {
          e.preventDefault();
          if (!name.value.trim()) return name.focus();
          await api("/api/customers", {
            json: {
              name: name.value.trim(),
              phone: phone.value.trim() || null,
            },
          });
          toast(tr("saved"));
          route();
        },
      },
      h("h2", {}, tr("new_customer")),
      name,
      phone,
      h(
        "div",
        {},
        h("button", { class: "btn btn-primary", type: "submit" }, tr("save")),
      ),
    ),
  );
}

async function viewSettings(root) {
  const s = await api("/api/settings");
  const input = (key, label, attrs = {}) => [
    h("label", { for: `set-${key}` }, label),
    h("input", {
      type: "text",
      id: `set-${key}`,
      value: s[key] || "",
      ...attrs,
    }),
  ];
  const lang = h(
    "select",
    { class: "field", id: "set-language" },
    [
      ["hi", "Hinglish"],
      ["en", "English"],
      ["kn", "ಕನ್ನಡ"],
    ].map(([v, l]) => h("option", { value: v, selected: s.language === v }, l)),
  );
  const form = h(
    "form",
    { class: "panel stack" },
    ...input("business_name", tr("business_name")),
    ...input("upi_vpa", tr("upi"), {
      placeholder: "yourname@okaxis",
      autocapitalize: "off",
      spellcheck: "false",
    }),
    ...input("owner_phone", tr("owner_phone"), {
      type: "tel",
      inputmode: "tel",
    }),
    h("label", { for: "set-language" }, tr("language")),
    lang,
    h(
      "div",
      {},
      h("button", { class: "btn btn-primary", type: "submit" }, tr("save")),
    ),
  );
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/settings", {
        method: "PUT",
        json: {
          business_name: $("#set-business_name").value,
          upi_vpa: $("#set-upi_vpa").value,
          owner_phone: $("#set-owner_phone").value,
          language: lang.value,
        },
      });
      setLang(lang.value);
      toast(tr("saved"));
    } catch (err) {
      toast(err.message);
    }
  });
  const cfg = state.config;
  const line = (label, on, onText, offText) =>
    h(
      "li",
      {},
      h("span", {}, label),
      h("span", { class: on ? "state on" : "state" }, on ? onText : offText),
    );
  root.append(
    h("h1", { class: "page-title" }, tr("settings_title")),
    h(
      "div",
      { class: "stack-l" },
      form,
      h(
        "section",
        { class: "panel" },
        h("h2", { style: "margin-bottom:.75rem" }, tr("services")),
        h(
          "ul",
          { class: "status-list" },
          line(
            "Wispr Flow dictation",
            cfg.wispr,
            "Connected (API)",
            "App or browser mic",
          ),
          line(
            "Customer voice notes",
            cfg.speech,
            cfg.primary_asr === "sarvam"
              ? "On (Sarvam Saaras)"
              : "On (Wispr Flow)",
            "Off: add a Wispr Flow key",
          ),
          line(
            "Cross-check and timestamps",
            cfg.second_asr !== "none",
            cfg.second_asr === "sarvam" ? "Sarvam Saaras" : cfg.second_asr,
            "Off: add a Sarvam key",
          ),
          line("AI extraction", cfg.llm, "On", "Rules only"),
          line("Version", true, cfg.version, cfg.version),
        ),
      ),
    ),
  );
}

// ------------------------------------------------------------------ router
function setLang(lang) {
  state.lang = lang;
  localStorage.setItem("pakka.lang", lang);
  document.documentElement.lang = lang;
  document
    .querySelectorAll("#langs button")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.lang === lang)),
    );
}

async function route() {
  clearTimeout(state.pollTimer);
  state.pollTimer = null;
  const root = $("#view");
  const [path, query] = (location.hash.slice(1) || "/").split("?");
  const params = new URLSearchParams(query || "");
  setChrome(path);
  const fresh = h("div");
  try {
    const m = path.match(/^\/orders\/(\d+)$/);
    if (m) await viewOrder(fresh, m[1]);
    else if (path === "/new") await viewNew(fresh, params);
    else if (path === "/customers") await viewCustomers(fresh);
    else if (path === "/settings") await viewSettings(fresh);
    else await viewHome(fresh);
  } catch (err) {
    fresh.append(h("div", { class: "empty" }, h("p", {}, err.message)));
  }
  root.replaceChildren(fresh);
  if (!state.pollTimer) window.scrollTo({ top: 0 });
}

async function boot() {
  document.querySelectorAll("#langs button").forEach((b) =>
    b.addEventListener("click", () => {
      setLang(b.dataset.lang);
      route();
    }),
  );
  setLang(state.lang);
  try {
    state.config = await api("/api/config");
  } catch {
    state.config = {
      speech: false,
      speech_message: "Server not reachable",
      second_asr: "none",
      llm: false,
      wispr: false,
      version: "-",
    };
  }
  window.addEventListener("hashchange", route);
  route();
  if ("serviceWorker" in navigator)
    navigator.serviceWorker.register("/sw.js").catch(() => {});
}

boot();
