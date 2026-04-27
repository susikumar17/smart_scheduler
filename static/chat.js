function sendMessage(){
    let message = document.getElementById("message").value;
    if(message.trim() === "") return;
    let chatbox = document.getElementById("chatbox");
    chatbox.innerHTML += `<p class="user">${message}</p>`;
    fetch("/chat",{
        method:"POST",
        headers:{
            "Content-Type":"application/json"
        },
        body:JSON.stringify({message:message})
    })
    .then(res=>res.json())
    .then(data=>{
        chatbox.innerHTML += `<p class="bot">${data.response}</p>`;
        chatbox.scrollTop = chatbox.scrollHeight;
    });
    document.getElementById("message").value="";
}