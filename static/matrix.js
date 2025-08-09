document.addEventListener('DOMContentLoaded', () => {
    const quadrants = document.querySelectorAll('.quadrant-content');
    
    // Add event listeners to tasks
    document.querySelectorAll('.draggable-task').forEach(task => {
        task.addEventListener('dragstart', handleDragStart);
        task.addEventListener('dragend', handleDragEnd);
    });

    // Add event listeners to quadrants
    quadrants.forEach(quadrant => {
        quadrant.addEventListener('dragover', handleDragOver);
        quadrant.addEventListener('drop', handleDrop);
    });
});

function handleDragStart(e) {
    e.dataTransfer.setData('text/plain', e.target.dataset.taskId);
    e.target.classList.add('dragging');
}

function handleDragEnd(e) {
    e.target.classList.remove('dragging');
}

function handleDragOver(e) {
    e.preventDefault();
    e.currentTarget.classList.add('drag-over');
}

function handleDrop(e) {
    e.preventDefault();
    e.currentTarget.classList.remove('drag-over');
    
    const taskId = e.dataTransfer.getData('text/plain');
    const quadrantElement = e.currentTarget.closest('.quadrant');
    const quadrantClasses = ['urgent-important', 'urgent-not-important', 'not-urgent-important', 'not-urgent-not-important'];
    const newQuadrant = Array.from(quadrantElement.classList).find(c => quadrantClasses.includes(c));
    
    // Update backend first
    fetch(`/update_quadrant/${taskId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ quadrant: newQuadrant })
    })
    .then(response => response.json())
    .then(data => {
        if (data.quadrant) {
            const taskElement = document.querySelector(`[data-task-id="${taskId}"]`);
            // Use the confirmed quadrant from backend response
            taskElement.setAttribute('data-quadrant', data.quadrant);
            // Find the correct quadrant container using the confirmed value
            const quadrantContainer = document.querySelector(`.${data.quadrant} .quadrant-content`);
            quadrantContainer.appendChild(taskElement);
        } else {
            console.error('Update failed:', response.status, response.statusText);
        }
    })
    .catch(error => {
        console.error('Network error:', error);
    });
}
