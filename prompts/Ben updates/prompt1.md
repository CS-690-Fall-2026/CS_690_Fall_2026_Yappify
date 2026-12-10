# Backend Update
Update the API and backend to have the following
## Users and User Management
* Add a new table for users with fields for user ID, username, and timestamps for account creation and last login.
* Implement user registration and login endpoints.
  * Skip passwords and authentication for now, but ensure that the endpoints can accept and return user data in JSON format.
* Make a POST, PATCH, GET, and DELETE endpoint for user management.

## User Following
* Implement an API endpoint to allow users to follow and unfollow other users.
* Add a new table to track user follow relationships, with fields for follower ID, followed ID, and timestamps for when the follow action occurred.

## User Comments and Likes
* Implement endpoints for users to comment on clips and like clips.
* Add a new table for comments with fields for comment ID, user ID, clip ID, comment text, and timestamps for when the comment was created.
* Add a new table for likes with fields for like ID, user ID, clip ID, and timestamps for when the like was created.
* add endpoints to retrieve comments and likes for a specific clip, as well as endpoints to retrieve all comments and likes made by a specific user.
* Add endpoints to delete comments and likes, ensuring that users can only delete their own comments and likes.

# Revamp for uploading audio clips backend
* Implement an endpoint to allow users to upload audio clips. 
* Update the table for audio clips with fields for clip ID, user ID, clip title, clip description (optional), transcript (optional), and timestamps for when the clip was uploaded.
* Implement APIs for creating, retrieving, and deleting audio clips.
* Enforce a 60-second limit on uploaded audio clips, returning an error if the uploaded clip exceeds this duration.
* Add an endpoint to retrieve all clips uploaded by a specific user, as well as an endpoint to retrieve all clips in the system.



For all APIs, pagination should be implemented for endpoints that return lists of items (e.g., clips, comments, likes). 
The pagination should support query parameters for page number and page size, with sensible defaults and maximum limits to prevent excessive data retrieval.

Pass auth via a header with the user ID for now, and ensure that all endpoints that require user context check for the presence of this header and validate the user ID against the users table.
Also implement swaggger api docs for the backend

