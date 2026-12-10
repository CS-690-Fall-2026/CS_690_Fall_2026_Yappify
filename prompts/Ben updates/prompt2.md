Make a frontend for the application using the new UI

Make sure its mobile-friendly and responsive, with a clean and intuitive design. The frontend should allow users to:
- create and log in to their accounts using the new user management endpoints and header-based authentication.
- upload audio clips with titles, descriptions, and optional transcripts, ensuring that the 60-second limit is enforced on the frontend as well.
- view a list of their uploaded clips, with pagination
- browse a feed of clips from other users, with pagination and the ability to like and comment
- view comments and likes for each clip, with the ability to add and delete their own comments
- follow and unfollow other users, with a clear indication of the follow status
- view user profiles, including their uploaded clips, followers, and following lists
- Implement a search functionality to find users and clips based on usernames, titles, and tags
- Inlcude a swipeable audio play feed that includes a custom audio visualizer using HTML5 Canvas and Web Audio API, with the ability to pause, play, and skip clips.
- if there is a transcript for a clip, display it in a collapsible section below the audio player, with the ability to expand and collapse the transcript as needed.
- Allow users to upload and view audio clips in various formats (e.g., MP3, WAV, OGG), with proper handling of unsupported formats and error messages.
- Implement a alert system to notify users of successful actions (e.g., clip uploaded, comment added) and errors (e.g., failed upload, invalid file format).